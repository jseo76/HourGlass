"""Search USPTO patents and applications through the Open Data Portal (ODP) API.

Setup (once):
  1. Copy .env.example to .env in the HourGlass folder.
  2. Put your key after USPTO_API_KEY= in .env. The .env file is never uploaded to GitHub.

Use:
  python tools/uspto_search.py "original content" billing invoice
  python tools/uspto_search.py --title "legal invoice"           # words in the title only
  python tools/uspto_search.py --app 11130819                     # one application by number
  python tools/uspto_search.py --limit 100 "time entries" attorney

Results print on screen and save to results/uspto_<date-time>.csv (open it in Excel).
Only the Python standard library is used.
"""
import argparse
import csv
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.uspto.gov/api/v1/patent/applications"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def api_key():
    key = os.environ.get("USPTO_API_KEY", "").strip()
    env = os.path.join(ROOT, ".env")
    if not key and os.path.exists(env):
        for line in open(env, encoding="utf-8"):
            name, _, value = line.partition("=")
            if name.strip() == "USPTO_API_KEY":
                key = value.strip().strip('"').strip("'")
    if not key:
        sys.exit("No API key. Copy .env.example to .env and put your key after USPTO_API_KEY=")
    return key


def call(url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method="POST" if data else "GET",
                                 headers={"X-API-KEY": api_key(), "Accept": "application/json",
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:500]
        if e.code in (401, 403):
            sys.exit(f"The USPTO refused the key ({e.code}). Check USPTO_API_KEY in .env.\n{msg}")
        if e.code == 429:
            sys.exit("Too many requests. The USPTO limits how fast you can search; wait a minute and try again.")
        sys.exit(f"USPTO error {e.code}:\n{msg}")
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach the USPTO: {e.reason}")


def row(rec):
    m = rec.get("applicationMetaData", {}) or {}
    return {
        "application_number": rec.get("applicationNumberText", ""),
        "title": m.get("inventionTitle", ""),
        "filing_date": m.get("filingDate", ""),
        "status": m.get("applicationStatusDescriptionText", ""),
        "patent_number": m.get("patentNumber", ""),
        "publication_number": m.get("earliestPublicationNumber", ""),
        "applicant": m.get("firstApplicantName", "") or m.get("firstInventorName", ""),
        "google_patents": ("https://patents.google.com/patent/US" + m["patentNumber"]) if m.get("patentNumber")
        else (("https://patents.google.com/patent/" + m["earliestPublicationNumber"]) if m.get("earliestPublicationNumber") else ""),
    }


def main():
    p = argparse.ArgumentParser(description="Search USPTO patents and applications.")
    p.add_argument("words", nargs="*", help="search words (quotes keep a phrase together)")
    p.add_argument("--title", action="store_true", help="match words in the title only")
    p.add_argument("--app", help="look up one application number, e.g. 11130819")
    p.add_argument("--limit", type=int, default=50, help="how many results (default 50)")
    a = p.parse_args()

    if a.app:
        data = call(f"{API}/{a.app.replace('/', '').replace(',', '')}")
    else:
        if not a.words:
            p.error("give search words, or --app NUMBER")
        terms = " AND ".join(f'"{w}"' if " " in w else w for w in a.words)
        q = f"applicationMetaData.inventionTitle:({terms})" if a.title else terms
        data = call(f"{API}/search", {"q": q, "pagination": {"offset": 0, "limit": a.limit}})

    recs = data.get("patentFileWrapperDataBag", []) or []
    rows = [row(r) for r in recs]
    print(f"{data.get('count', len(rows))} found, showing {len(rows)}\n")
    for r in rows:
        print(f"{r['application_number']:<12} {r['filing_date']:<11} {r['status'][:28]:<28} {r['title'][:90]}")
    if rows:
        os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
        out = os.path.join(ROOT, "results", "uspto_" + dt.datetime.now().strftime("%Y%m%d_%H%M%S") + ".csv")
        with open(out, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(f"\nSaved: {out}")


if __name__ == "__main__":
    main()
