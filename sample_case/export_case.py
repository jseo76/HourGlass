"""Write the sample case as a standard HourGlass case folder (sample_case/out), the format WordWorth and PadLock read:
case.json, firms.json, documents.json, entries.json, ledger.json (documents/ is already there)."""
import json, os, string, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facts import FIRMS, CASE_NO, SAMPLE
import invoice_data as D

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LEAD = {"CV": "BC", "LF": "ML", "RP": "DR"}
DISCHARGED = {"LF": "2025-09-02"}                      # the wife fired her first lawyer
FIRM_BUSINESS = {"W101", "W118", "W119", "W201"}       # engagement letters, the refusal letter, the final statement letter


def title(d):
    if d["kind"] == "record":
        return d["title"]
    if d.get("form_no"):
        return f"{d['form_no']} {string.capwords(d['form_title'].lower())}"
    if d.get("subject") or d.get("re"):
        return d.get("subject") or d.get("re")
    t = d["title"]
    return string.capwords(" ".join(t).lower()) if isinstance(t, list) else t


def main():
    json.dump(dict(title="In re Marriage of Hale", case_no=CASE_NO, banner=SAMPLE), open(os.path.join(OUT, "case.json"), "w"), indent=1)
    firms = {}
    for fid in ("CV", "LF", "RP"):
        f = FIRMS[fid]
        people = {tk: dict(name=n, role=role, rate=rate,
                           rate_changes=[dict({"from": "2026-01-01", "rate": D.RATES_2026[tk]})] if tk in D.RATES_2026 else [])
                  for tk, (n, role, rate) in f["people"].items()}
        firms[fid] = dict(name=f["name"], short=f["short"], client=f["client"], lead=LEAD[fid], people=people,
                          **({"discharged_on": DISCHARGED[fid]} if fid in DISCHARGED else {}))
    json.dump(firms, open(os.path.join(OUT, "firms.json"), "w"), indent=1)
    docs = json.load(open(os.path.join(OUT, "docs.json")))
    keep = ("id", "date", "kind", "file", "pages", "main_pages", "nocaption", "form_title", "author")
    json.dump([dict({k: d[k] for k in keep if k in d}, title=title(d), firm_business=d["id"] in FIRM_BUSINESS) for d in docs],
              open(os.path.join(OUT, "documents.json"), "w"), indent=1)
    b = json.load(open(os.path.join(OUT, "billing.json")))
    json.dump(b["entries"], open(os.path.join(OUT, "entries.json"), "w"), indent=1)
    json.dump(b["ledger"], open(os.path.join(OUT, "ledger.json"), "w"), indent=1)
    print("case folder written:", OUT)


if __name__ == "__main__":
    main()
