"""Redesign Leads — web-design customer finding for The Office.

Flow:  find_redesign_leads(niche, city)  →  Google Maps businesses (Apify)  →  audit each website  →
       score = how bad the site is × how healthy the business is  →  70+ saved for the Closer (track "redesign")
       →  you get a mockup brief + alert  →  attach_mockup(lead, url)  →  Closer sends the first touch with your mockup.

.env:  APIFY_TOKEN=...              (apify.com → Settings → Integrations)
       APIFY_MAPS_ACTOR=compass~crawler-google-places
       REDESIGN_SENDER_NAME=...   REDESIGN_PORTFOLIO=https://...   REDESIGN_BOOKING=https://cal.com/...
       REDESIGN_ADDRESS="Your business postal address"   (required in commercial email — CAN-SPAM)
       REDESIGN_PRICE_STARTER=1500  REDESIGN_PRICE_PRO=3500
GOOGLE_PLACES_API_KEY=...   (preferred, cheaper than Apify) — used for real lookups even while DRY_RUN=1, because searching
       and auditing only READ public pages. DRY_RUN still blocks every email/charge.
Sample data is used ONLY when no search key is set; results are marked "sample": true so nobody mistakes them for real leads."""
import json
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import date

from office import config
from office.sdk import on, tool

THIS_YEAR = date.today().year
UA = "Mozilla/5.0 (compatible; OfficeRedesignAudit/1.0)"
NICHE_VALUE = {"dentist": 4500, "law": 5000, "lawyer": 5000, "attorney": 5000, "plumber": 3000, "hvac": 3500, "roofer": 3500,
               "contractor": 3500, "salon": 2000, "spa": 2500, "restaurant": 1800, "chiropractor": 3500, "vet": 3500,
               "real estate": 3000, "landscap": 2500, "auto": 2500, "clinic": 4000, "med spa": 4000}


def _env(k, d=""):
    return os.getenv(k, d)


def _sample_mode():
    return not (_env("GOOGLE_PLACES_API_KEY") or _env("APIFY_TOKEN"))


def _value(niche):
    n = niche.lower()
    return next((v for k, v in NICHE_VALUE.items() if k in n), int(_env("REDESIGN_PRICE_STARTER", "1500")) * 2)


# ---------------------------------------------------------------- audit
CHECKS = {  # id: (points, plain-English issue for the pitch)
    "broken": (60, "the website doesn't load"),
    "no_website": (55, "there's no website at all — only the Google listing"),
    "no_https": (15, "browsers show it as \"Not secure\" (no HTTPS)"),
    "not_mobile": (20, "it isn't built for phones, where most visitors come from"),
    "old_copyright": (10, "the footer says © {year}, so it looks unmaintained"),
    "slow": (10, "it takes {secs}s to load (visitors leave after ~3s)"),
    "heavy": (5, "the homepage is {mb} MB — heavy on mobile data"),
    "diy_builder": (8, "it's on a DIY builder ({builder}) template"),
    "old_wordpress": (8, "it runs an old WordPress version ({ver})"),
    "no_title": (5, "no page title or description for Google"),
    "no_contact": (8, "there's no contact form or click-to-call button"),
    "no_analytics": (3, "no analytics, so they can't see what visitors do"),
    "tables_layout": (6, "it uses an old table-based layout"),
}


def _issue(key, **kw):
    pts, text = CHECKS[key]
    return {"id": key, "points": pts, "text": text.format(**kw)}


def audit(url: str) -> dict:
    if not url:
        return {"url": "", "issues": [_issue("no_website")], "score": CHECKS["no_website"][0]}
    if _sample_mode():
        seed = sum(map(ord, url))
        pool = ["no_https", "not_mobile", "old_copyright", "slow", "diy_builder", "no_contact", "no_title", "old_wordpress"]
        picked = [pool[(seed + i * 3) % len(pool)] for i in range(3 + seed % 4)]
        issues = [_issue(k, year=THIS_YEAR - 6, secs=5.8, mb=4.2, builder="Wix", ver="4.9") for k in dict.fromkeys(picked)]
        return {"url": url, "issues": issues, "score": min(100, sum(i["points"] for i in issues)), "dry_run": True}
    issues, u = [], url if url.startswith("http") else "http://" + url
    t0 = time.time()
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            final, raw = r.geturl(), r.read(6_000_000)
    except Exception as e:
        return {"url": url, "issues": [_issue("broken")], "score": CHECKS["broken"][0], "error": str(e)[:200]}
    secs = round(time.time() - t0, 1)
    html = raw.decode("utf-8", "ignore")
    low = html.lower()
    if not final.startswith("https://"):
        issues.append(_issue("no_https"))
    if 'name="viewport"' not in low and "name='viewport'" not in low:
        issues.append(_issue("not_mobile"))
    years = [int(y) for y in re.findall(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?(\d{4})", low)]
    if years and max(years) < THIS_YEAR - 1:
        issues.append(_issue("old_copyright", year=max(years)))
    if secs > 3:
        issues.append(_issue("slow", secs=secs))
    if len(raw) > 3_000_000:
        issues.append(_issue("heavy", mb=round(len(raw) / 1e6, 1)))
    for b in ("wix", "godaddy", "weebly", "jimdo", "site123"):
        if b in low[:200000] and ("generator" in low or b + ".com" in low):
            issues.append(_issue("diy_builder", builder=b.capitalize()))
            break
    m = re.search(r'content="wordpress (\d+\.\d+)', low)
    if m and float(m.group(1)) < 6.0:
        issues.append(_issue("old_wordpress", ver=m.group(1)))
    if "<title" not in low or 'name="description"' not in low:
        issues.append(_issue("no_title"))
    if "<form" not in low and "tel:" not in low:
        issues.append(_issue("no_contact"))
    if not any(x in low for x in ("gtag(", "googletagmanager", "plausible", "analytics.js", "fathom", "clarity.ms")):
        issues.append(_issue("no_analytics"))
    if low.count("<table") >= 4 and "<div" not in low[:5000]:
        issues.append(_issue("tables_layout"))
    return {"url": final, "load_seconds": secs, "issues": issues, "score": min(100, sum(i["points"] for i in issues))}


# ---------------------------------------------------------------- businesses
SAMPLE = [
    {"title": "Oak Hill Family Dental", "website": "http://oakhilldental.example", "phone": "+1 512-555-0141", "emails": ["office@oakhilldental.example"], "totalScore": 4.8, "reviewsCount": 212, "categoryName": "Dentist"},
    {"title": "Riverside Plumbing Co.", "website": "http://riversideplumbing.example", "phone": "+1 512-555-0177", "emails": ["jim@riversideplumbing.example"], "totalScore": 4.6, "reviewsCount": 98, "categoryName": "Plumber"},
    {"title": "Bella Nails & Spa", "website": "", "phone": "+1 512-555-0102", "emails": [], "totalScore": 4.7, "reviewsCount": 340, "categoryName": "Nail salon"},
    {"title": "Hartman Law Office", "website": "http://hartmanlaw.example", "phone": "+1 512-555-0190", "emails": ["info@hartmanlaw.example"], "totalScore": 4.9, "reviewsCount": 61, "categoryName": "Lawyer"},
    {"title": "Quick Lube Express", "website": "https://quicklube.example", "phone": "+1 512-555-0123", "emails": ["hello@quicklube.example"], "totalScore": 3.4, "reviewsCount": 22, "categoryName": "Oil change"},
]


EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _site_emails(url):
    """Public emails from the homepage + /contact (free; Google Places has no emails)."""
    if not url:
        return []
    found = []
    for u in (url, url.rstrip("/") + "/contact"):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=12) as r:
                body = r.read(600_000).decode("utf-8", "ignore")
        except Exception:
            continue
        for e in EMAIL_RE.findall(body):
            e = e.lower()
            if e not in found and not any(x in e for x in ("example.", "sentry", "wixpress", ".png", ".jpg", "@2x")):
                found.append(e)
    return found[:3]


def _places(niche, city, limit):
    fields = "places.displayName,places.websiteUri,places.nationalPhoneNumber,places.rating,places.userRatingCount,places.businessStatus"
    req = urllib.request.Request("https://places.googleapis.com/v1/places:searchText",
                                 data=json.dumps({"textQuery": f"{niche} in {city}", "pageSize": min(limit, 20)}).encode(),
                                 headers={"Content-Type": "application/json", "X-Goog-Api-Key": _env("GOOGLE_PLACES_API_KEY"),
                                          "X-Goog-FieldMask": fields})
    with urllib.request.urlopen(req, timeout=30) as r:
        places = json.loads(r.read()).get("places", [])
    out = []
    for p in places:
        if p.get("businessStatus", "OPERATIONAL") != "OPERATIONAL":
            continue
        site = p.get("websiteUri") or ""
        out.append({"title": (p.get("displayName") or {}).get("text"), "website": site, "phone": p.get("nationalPhoneNumber"),
                    "totalScore": p.get("rating"), "reviewsCount": p.get("userRatingCount"), "emails": _site_emails(site)})
    return out


def maps_search(niche: str, city: str, limit: int) -> list:
    if _env("GOOGLE_PLACES_API_KEY"):
        return _places(niche, city, limit)
    if _sample_mode():
        return [dict(b, sample=True) for b in SAMPLE[:limit]]
    token = _env("APIFY_TOKEN")
    if not token:
        raise RuntimeError("Set APIFY_TOKEN in .env (apify.com → Settings → Integrations)")
    actor = _env("APIFY_MAPS_ACTOR", "compass~crawler-google-places")
    body = {"searchStringsArray": [niche], "locationQuery": city, "maxCrawledPlacesPerSearch": limit, "language": "en",
            "scrapeContacts": True, "skipClosedPlaces": True}
    url = f"https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items?token={urllib.parse.quote(token)}&timeout=280"
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())


def score(biz: dict, a: dict) -> int:
    """Bad site (0-100) × healthy business. A 4.8★ / 200-review business with a broken site is the best lead."""
    rating, reviews = biz.get("totalScore") or 0, biz.get("reviewsCount") or 0
    health = (0.5 if rating >= 4.5 else 0.35 if rating >= 4.0 else 0.15) + (0.5 if reviews >= 100 else 0.35 if reviews >= 30 else 0.15)
    return int(round(min(100, a["score"] * 1.15) * 0.65 + health * 100 * 0.35))


def _email(biz):
    e = biz.get("emails") or biz.get("email") or []
    return e[0] if isinstance(e, list) and e else (e if isinstance(e, str) else "")


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def _pitch_lines(issues, n=3):
    return "\n".join(f"- {i['text'][0].upper() + i['text'][1:]}" for i in sorted(issues, key=lambda x: -x["points"])[:n])


# ---------------------------------------------------------------- tools
@tool("audit_website", "Audit one website for redesign problems (HTTPS, mobile, speed, old copyright, DIY builder, contact). Returns issues + score 0-100.",
      {"url": {"type": "string"}}, counts_as="searches_day")
def audit_website(args, api):
    return audit(args["url"])


@tool("find_redesign_leads",
      "Find local businesses (Google Maps) in a niche + city, audit each website, and save the best (score 70+) for the Closer. "
      "Prefer niches where a client is worth $2k+: dentists, lawyers, HVAC, roofers, med spas, chiropractors.",
      {"niche": {"type": "string"}, "city": {"type": "string"}, "limit": {"type": "integer"}}, counts_as="searches_day")
def find_redesign_leads(args, api):
    niche, city, limit = args["niche"], args["city"], max(1, min(int(args.get("limit") or 20), 100))
    saved, skipped = [], []
    for biz in maps_search(niche, city, limit):
        name = biz.get("title") or biz.get("name")
        if not name:
            continue
        a = audit(biz.get("website") or biz.get("url") or "")
        s = score(biz, a)
        email = _email(biz)
        if s < 70 or not (email or biz.get("phone")):
            skipped.append({"name": name, "score": s})
            continue
        top = sorted(a["issues"], key=lambda x: -x["points"])
        deal = api.save_lead(name, biz.get("phone") or email, email=email, channel="Email" if email else "Call script",
                             value=_value(niche), score=s, track="redesign", needs_mockup=True, website=a["url"],
                             issues=a["issues"], niche=niche, city=city,
                             rating=biz.get("totalScore"), reviews=biz.get("reviewsCount"),
                             vars={"issue_1": top[0]["text"] if top else "", "issue_2": top[1]["text"] if len(top) > 1 else "",
                                   "issues_list": _pitch_lines(a["issues"]), "niche": niche, "city": city,
                                   "rating": biz.get("totalScore") or "", "reviews": biz.get("reviewsCount") or "",
                                   "sender_name": _env("REDESIGN_SENDER_NAME", "Your name"), "portfolio_link": _env("REDESIGN_PORTFOLIO", ""),
                                   "booking_link": _env("REDESIGN_BOOKING", "https://example.com/book"),
                                   "sender_address": _env("REDESIGN_ADDRESS", "ADD YOUR POSTAL ADDRESS"),
                                   "price_starter": "$" + _env("REDESIGN_PRICE_STARTER", "1500"),
                                   "price_pro": "$" + _env("REDESIGN_PRICE_PRO", "3500")})
        if deal:
            saved.append({"id": deal["id"], "name": name, "score": s, "issues": len(a["issues"])})
    note = "SAMPLE DATA: no GOOGLE_PLACES_API_KEY set, these are not real businesses." if _sample_mode() else ""
    return {"saved": saved, "skipped": len(skipped), "warning": note,
            "next": "Coder builds a homepage preview for each saved lead (save_preview); the owner reviews, hosts it, then attach_mockup(lead, url)."}


@tool("attach_mockup", "Attach the owner's mockup link (Figma, image, Loom, staging URL) to a redesign lead so the Closer can send the first email.",
      {"lead": {"type": "string"}, "url": {"type": "string"}})
def attach_mockup(args, api):
    deal = api.update_lead(args["lead"], mockup_url=args["url"], vars={"mockup_link": args["url"]})
    return {"ok": True, "lead": deal["name"], "status": "Closer will send the first touch on its next step"}


@tool("mockups_needed", "List redesign leads waiting for a mockup.", {}, agents=["product_builder"])
def mockups_needed(args, api):
    deals = api.leads().get("deals", [])
    return [{"id": d["id"], "name": d["name"], "website": d.get("website"), "score": d["score"],
             "top_issues": [i["text"] for i in (d.get("issues") or [])[:3]]}
            for d in deals if d.get("track") == "redesign" and d.get("needs_mockup") and not d.get("mockup_url")]


@tool("lead_brief", "Everything known about one redesign lead: website, rating, reviews and the real audit issues. Read this before building a preview.",
      {"lead": {"type": "string"}}, agents=["product_builder"])
def lead_brief(args, api):
    d = next((x for x in api.leads().get("deals", []) if x["id"] == args["lead"] or x["name"].lower() == args["lead"].lower()), None)
    if not d:
        return {"error": "No lead with that id or name. Call mockups_needed first."}
    return {k: d.get(k) for k in ("id", "name", "website", "niche", "city", "rating", "reviews", "issues", "score")}


@tool("save_preview", "Save a finished one-page homepage preview (complete, self-contained HTML with inline CSS, the business's real name, "
      "services and city, a click-to-call button, mobile-friendly) for a redesign lead. The owner reviews it before anything is sent.",
      {"lead": {"type": "string"}, "html": {"type": "string"}}, agents=["product_builder"])
def save_preview(args, api):
    d = next((x for x in api.leads().get("deals", []) if x["id"] == args["lead"] or x["name"].lower() == args["lead"].lower()), None)
    if not d:
        return {"error": "No lead with that id or name. Call mockups_needed first."}
    html = args["html"]
    if "<html" not in html.lower() or len(html) < 800:
        return {"error": "Send a complete HTML page (with <html>, inline styles, real content). This one is too short."}
    path = api.write_file("product_builder", f"previews/{_slug(d['name'])}/index.html", html)
    api.update_lead(d["id"], preview_path=path)
    api.notify_owner(f"Preview ready for {d['name']}: {path}. Review it, host it (e.g. Netlify Drop), then attach the link: "
                     f"python plugins/redesign-leads/cli.py mockup {d['id']} <public-url>")
    return {"saved": path, "next": "Owner reviews + hosts it, then attaches the link. Move on to the next lead."}


# ---------------------------------------------------------------- events
@on("lead.added")
def brief(payload, api):
    if payload.get("track") != "redesign":
        return
    lines = [f"# Mockup brief — {payload['name']}", "",
             f"- Website: {payload.get('website') or '(none)'}",
             f"- Niche / city: {payload.get('niche')} · {payload.get('city')}",
             f"- Google: {payload.get('rating')}★ · {payload.get('reviews')} reviews",
             f"- Lead score: {payload['score']} · est. value USD {payload['value']:,.0f}", "",
             "## What's wrong (use these in the pitch)", _pitch_lines(payload.get("issues") or [], 6), "",
             "## Mockup checklist",
             "- Homepage hero only — 1 screen desktop + 1 phone. 30-45 minutes max.",
             "- Use their real logo, photos from the Google listing, and their best review as a quote.",
             "- Big click-to-call / book button above the fold.",
             "- Export a PNG or share a Figma/Framer link, then run:",
             f"  python plugins/redesign-leads/cli.py mockup {payload['id']} <url>"]
    path = api.write_file("closer", f"mockups/{_slug(payload['name'])}.md", "\n".join(lines))
    api.notify_owner(f"New redesign lead: {payload['name']} (score {payload['score']}). Mockup brief → {path}")
