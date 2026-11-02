"""Lead sources: Google Places (local businesses) + Apollo (people at companies) + a free website contact check.
Keys in .env: GOOGLE_PLACES_API_KEY, APOLLO_API_KEY. Both are read-only lookups; nothing is sent to leads."""
import json
import os
import re
import urllib.error
import urllib.request

from office.sdk import tool

UA = {"User-Agent": "Mozilla/5.0 (compatible; OfficeLeadBot/1.0)"}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SKIP = ("example.", "sentry", "wixpress", "@2x", ".png", ".jpg", "godaddy", "domain.com")


def _post(url, body, headers):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{url.split('/')[2]} said {e.code}: {e.read().decode()[:300]}")


# ---------------------------------------------------------------- Google Places
def places(query, limit=20):
    key = os.getenv("GOOGLE_PLACES_API_KEY")
    if not key:
        return {"error": "GOOGLE_PLACES_API_KEY is not set in .env"}
    fields = ("places.displayName,places.formattedAddress,places.websiteUri,places.nationalPhoneNumber,"
              "places.rating,places.userRatingCount,places.businessStatus,places.googleMapsUri")
    data = _post("https://places.googleapis.com/v1/places:searchText",
                 {"textQuery": query, "pageSize": max(1, min(int(limit), 20))},
                 {"X-Goog-Api-Key": key, "X-Goog-FieldMask": fields})
    out = []
    for p in data.get("places", []):
        if p.get("businessStatus", "OPERATIONAL") != "OPERATIONAL":
            continue
        out.append({"name": (p.get("displayName") or {}).get("text"), "address": p.get("formattedAddress"),
                    "website": p.get("websiteUri"), "phone": p.get("nationalPhoneNumber"),
                    "rating": p.get("rating"), "reviews": p.get("userRatingCount"), "maps": p.get("googleMapsUri"),
                    "has_website": bool(p.get("websiteUri"))})
    return out


class PlacesSearch:
    """Search adapter: makes the built-in search_web tool return Google Places results."""
    def search(self, query):
        res = places(query)
        return res if isinstance(res, list) else [res]


@tool("find_local_businesses", "Find local businesses on Google Maps (name, website, phone, rating). "
      "Use queries like 'nail salons in Austin TX'. Businesses with no website or few reviews are often good leads.",
      {"query": {"type": "string"}, "limit": {"type": "integer", "description": "1-20"}},
      counts_as="searches_day", agents=["customer_finder", "marketing"])
def find_local_businesses(args, api):
    return places(args["query"], args.get("limit") or 20)


# ---------------------------------------------------------------- website check (free)
@tool("site_contacts", "Open a business website and pull public contact emails, social links and signs the site is outdated.",
      {"url": {"type": "string"}}, counts_as="searches_day", agents=["customer_finder"])
def site_contacts(args, api):
    url = args["url"] if args["url"].startswith("http") else "https://" + args["url"]
    pages, emails, socials, html = [url, url.rstrip("/") + "/contact"], set(), set(), ""
    for u in pages:
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15) as r:
                body = r.read(800_000).decode("utf-8", "ignore")
        except Exception:
            continue
        html = html or body
        emails |= {e.lower() for e in EMAIL.findall(body) if not any(s in e.lower() for s in SKIP)}
        socials |= set(re.findall(r"https?://(?:www\.)?(?:instagram|facebook|tiktok|linkedin)\.com/[^\s\"'<>]+", body))
    if not html:
        return {"url": url, "reachable": False, "note": "Site didn't load. That's a redesign lead in itself."}
    years = [int(y) for y in re.findall(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?(\d{4})", html, re.I)]
    return {"url": url, "reachable": True, "emails": sorted(emails)[:5], "socials": sorted(socials)[:6],
            "https": url.startswith("https"), "mobile_friendly": "viewport" in html.lower(),
            "copyright_year": max(years) if years else None,
            "builder": next((b for b in ("wix", "squarespace", "shopify", "wordpress", "godaddy") if b in html.lower()), None)}


# ---------------------------------------------------------------- Apollo
def _apollo(path, body):
    key = os.getenv("APOLLO_API_KEY")
    if not key:
        return {"error": "APOLLO_API_KEY is not set in .env"}
    base = os.getenv("APOLLO_BASE_URL", "https://api.apollo.io/api/v1")
    return _post(f"{base}/{path}", body, {"X-Api-Key": key, "Cache-Control": "no-cache"})


@tool("apollo_find_people", "Find decision-makers at companies with Apollo (no emails yet, free to search). "
      "titles e.g. ['owner','founder','marketing manager']; locations e.g. ['Austin, Texas']; keywords e.g. 'med spa'.",
      {"titles": {"type": "array", "items": {"type": "string"}},
       "locations": {"type": "array", "items": {"type": "string"}},
       "keywords": {"type": "string"},
       "max_employees": {"type": "integer", "description": "0 = any"}},
      counts_as="searches_day", agents=["customer_finder"])
def apollo_find_people(args, api):
    body = {"person_titles": args.get("titles") or [], "person_locations": args.get("locations") or [],
            "q_keywords": args.get("keywords") or "", "per_page": 25, "page": 1}
    if args.get("max_employees"):
        body["organization_num_employees_ranges"] = [f"1,{int(args['max_employees'])}"]
    data = _apollo(os.getenv("APOLLO_SEARCH_PATH", "mixed_people/api_search"), body)
    if "error" in data:
        return data
    return [{"apollo_id": p.get("id"), "name": " ".join(filter(None, [p.get("first_name"), p.get("last_name_obfuscated") or p.get("last_name")])),
             "title": p.get("title"), "company": (p.get("organization") or {}).get("name"),
             "website": (p.get("organization") or {}).get("website_url"), "has_email": p.get("has_email")}
            for p in data.get("people", [])]


@tool("apollo_get_email", "Reveal one person's work email with Apollo. Uses 1 Apollo credit, so only call it for leads you'll save (score 70+).",
      {"apollo_id": {"type": "string"}}, counts_as="searches_day", agents=["customer_finder"])
def apollo_get_email(args, api):
    data = _apollo("people/match", {"id": args["apollo_id"], "reveal_personal_emails": False})
    if "error" in data:
        return data
    p = data.get("person") or {}
    return {"name": p.get("name"), "title": p.get("title"), "email": p.get("email"),
            "email_status": p.get("email_status"), "company": (p.get("organization") or {}).get("name"),
            "linkedin": p.get("linkedin_url")}
