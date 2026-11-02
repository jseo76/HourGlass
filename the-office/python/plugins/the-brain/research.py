"""Opportunity Lab, part 1: research with evidence you can trust.

Every claim must come from a page the agent actually opened, and every quote must really be on that page (checked here).
Price quotes must come from pages opened in the last PRICE_MAX_AGE_DAYS days, because AI prices are falling fast.

.env:  BRAVE_API_KEY=...  (api-dashboard.search.brave.com, free tier)  or  TAVILY_API_KEY=...
       PRICE_MAX_AGE_DAYS=14   EVIDENCE_MAX_AGE_MONTHS=18
Reddit and Hacker News need no key."""
import hashlib
import html as htmlmod
import json
import math
import os
import re
import time
import urllib.error
import urllib.parse
import ipaddress
import socket
import urllib.request
from datetime import date, datetime

from office import config
from office.sdk import tool

UA = {"User-Agent": "Mozilla/5.0 (compatible; OpportunityLab/2.0; research)"}
SCOUT = ["opportunity_scout", "opportunity_skeptic"]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
BAD_EMAIL = ("example.", "sentry", "wixpress", ".png", ".jpg", ".gif", "@2x", "domain.com", "email.com")

# Where it's sold. Points = how much this channel helps reach $10k/month (Azure Marketplace is the main goal).
PLATFORMS = {
    "azure_marketplace": 20, "appsource": 18, "teams_app": 18, "copilot_agent": 18,
    "aws_marketplace": 16, "gcp_marketplace": 16,
    "salesforce_appexchange": 15, "servicenow_store": 15, "atlassian_marketplace": 14, "sap_store": 14,
    "chrome_web_store": 14, "edge_addons": 14, "google_workspace_marketplace": 14,
    "vscode_marketplace": 13, "jetbrains_marketplace": 13, "slack_app_directory": 12, "zoom_app_marketplace": 12,
    "microsoft_store": 12, "direct_enterprise_saas": 10,
    # Microsoft apps (AppSource / Partner Center): Office add-ins, Power Platform, Dynamics 365, Windows, Fabric
    "office_addin": 17, "outlook_addin": 17, "sharepoint_spfx": 16, "power_platform_connector": 16,
    "dynamics_365_app": 17, "microsoft_fabric_workload": 16, "windows_desktop_app": 12,
}
# Sold through Microsoft's commercial marketplace, so the revenue counts toward the Azure Marketplace milestone.
MICROSOFT_MARKETPLACE = {"azure_marketplace", "appsource", "teams_app", "copilot_agent", "office_addin", "outlook_addin",
                         "sharepoint_spfx", "power_platform_connector", "dynamics_365_app", "microsoft_fabric_workload"}
SIZES = ["one_day", "multi_day", "enterprise_giant"]
BANNED = ("website", "web design", "landing page builder", "social media", "instagram", "tiktok", "influencer",
          "content calendar", "seo blog", "consumer app", "beauty", "skincare", "salon", "marketing agency")


# ---------------------------------------------------------------- storage
def _dir():
    p = config.WORKSPACE / "opportunity_scout"
    (p / "reports").mkdir(parents=True, exist_ok=True)
    (p / "pages").mkdir(parents=True, exist_ok=True)
    return p


def _norm(url):
    u = urllib.parse.urlsplit(url.strip())
    return f"{u.netloc.lower().removeprefix('www.')}{u.path.rstrip('/')}"


def _key(url):
    return hashlib.sha1(_norm(url).encode()).hexdigest()[:16]


def _fetched() -> dict:
    f = _dir() / ".fetched.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _remember(url, title="", body="", text=None):
    d = _fetched()
    emails = sorted({e.lower().rstrip(".") for e in EMAIL.findall(body) if not any(b in e.lower() for b in BAD_EMAIL)})[:20]
    d[_norm(url)] = {"t": time.time(), "title": title[:200], "emails": emails}
    (_dir() / ".fetched.json").write_text(json.dumps(d), encoding="utf-8")
    (_dir() / "pages" / f"{_key(url)}.txt").write_text((text if text is not None else _text(body))[:300_000], encoding="utf-8")


def _page_text(url) -> str:
    f = _dir() / "pages" / f"{_key(url)}.txt"
    return f.read_text(encoding="utf-8") if f.exists() else ""


def _squash(s):
    s = htmlmod.unescape(s or "").lower()
    s = re.sub(r"[\u2018\u2019\u201c\u201d\"'`]", "", s)
    return re.sub(r"[^a-z0-9$%.,/+-]+", " ", s).strip()


def quote_on_page(url, quote) -> bool:
    q = _squash(quote)
    return len(q) >= 12 and q in _squash(_page_text(url))


def _age_days(url):
    e = _fetched().get(_norm(url))
    return (time.time() - e["t"]) / 86400 if e else None


CGNAT = ipaddress.ip_network("100.64.0.0/10")  # Tailscale addresses live here


def _public_http_url(url):
    """Only public web pages may be opened. Blocks the cloud metadata address, localhost, private networks and Tailscale devices,
    so a hostile page or document cannot steer an agent into the VM or the rest of the network."""
    p = urllib.parse.urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("only public http(s) pages can be opened")
    try:
        infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise ValueError("host not found")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified or ip in CGNAT:
            raise ValueError("that address is not a public web page")


class _PublicRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _public_http_url(newurl)  # every hop is checked, not just the first
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _get(url, headers=None, timeout=20, limit=1_500_000):
    _public_http_url(url)
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.build_opener(_PublicRedirects).open(req, timeout=timeout) as r:
        return r.read(limit).decode("utf-8", "ignore")


def _text(html):
    html = re.sub(r"(?is)<(script|style|noscript|svg).*?</\1>", " ", html)
    html = re.sub(r"(?s)<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", htmlmod.unescape(html)).strip()


# ---------------------------------------------------------------- research tools
@tool("research_search", "Search the web (Brave or Tavily). Use site: filters, e.g. 'site:azuremarketplace.microsoft.com knowledge', "
      "'site:appsource.microsoft.com copilot', 'site:aws.amazon.com/marketplace', 'site:console.cloud.google.com/marketplace', "
      "'site:appexchange.salesforce.com', 'site:store.servicenow.com', 'site:marketplace.atlassian.com', 'site:marketplace.visualstudio.com', "
      "'site:chromewebstore.google.com', 'site:g2.com reviews', job posts ('\"knowledge transfer\" retiring engineer job'). "
      "Add the current year to queries about prices. Open results with fetch_page before citing them.",
      {"query": {"type": "string"}}, counts_as="searches_day", agents=SCOUT + ["product_seller"])
def research_search(args, api):
    q = args["query"]
    if os.getenv("BRAVE_API_KEY"):
        data = json.loads(_get("https://api.search.brave.com/res/v1/web/search?" + urllib.parse.urlencode({"q": q, "count": 15}),
                               {"Accept": "application/json", "X-Subscription-Token": os.getenv("BRAVE_API_KEY")}))
        return [{"title": r.get("title"), "url": r.get("url"), "snippet": _text(r.get("description", "")), "age": r.get("age")}
                for r in (data.get("web") or {}).get("results", [])]
    if os.getenv("TAVILY_API_KEY"):
        req = urllib.request.Request("https://api.tavily.com/search", method="POST", headers={"Content-Type": "application/json"},
                                     data=json.dumps({"api_key": os.getenv("TAVILY_API_KEY"), "query": q, "max_results": 15}).encode())
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read())
        return [{"title": x.get("title"), "url": x.get("url"), "snippet": x.get("content", "")[:400]} for x in data.get("results", [])]
    return {"error": "No search key. Add BRAVE_API_KEY (free tier) or TAVILY_API_KEY to .env. reddit_search and hn_search still work."}


@tool("fetch_page", "Open a web page and read its text. Only pages opened here can be cited, and quotes are checked against this exact text.",
      {"url": {"type": "string"}}, counts_as="searches_day", agents=SCOUT + ["product_builder", "product_seller"])
def fetch_page(args, api):
    url = args["url"]
    try:
        raw = _get(url)
    except Exception as e:
        return {"url": url, "error": f"couldn't open: {e}"}
    title = (re.search(r"(?is)<title[^>]*>(.*?)</title>", raw) or [None, ""])[1].strip()
    text = _text(raw)
    _remember(url, title, raw, text)
    return {"url": url, "title": htmlmod.unescape(title), "opened": date.today().isoformat(),
            "emails_on_page": _fetched()[_norm(url)]["emails"], "text": text[:12000]}


@tool("reddit_search", "Search Reddit posts from the last year (no key). Good for real complaints and 'is there a tool that…' posts. "
      "subreddit optional (sysadmin, msp, Office365, ITManagers, humanresources, PLC, mainframe, AZURE, aws, googlecloud, salesforce, servicenow).",
      {"query": {"type": "string"}, "subreddit": {"type": "string"}}, counts_as="searches_day", agents=SCOUT + ["product_seller"])
def reddit_search(args, api):
    sub = (args.get("subreddit") or "").strip().strip("/").removeprefix("r/")
    base = f"https://www.reddit.com/r/{sub}/search.json" if sub else "https://www.reddit.com/search.json"
    qs = {"q": args["query"], "sort": "relevance", "t": "year", "limit": 25, **({"restrict_sr": 1} if sub else {})}
    try:
        data = json.loads(_get(base + "?" + urllib.parse.urlencode(qs)))
    except Exception as e:
        return {"error": f"Reddit didn't answer ({e}). Try research_search with site:reddit.com instead."}
    out = []
    for c in data.get("data", {}).get("children", []):
        p = c["data"]
        url = "https://www.reddit.com" + p["permalink"]
        body = f"{p.get('title', '')} {p.get('selftext', '')}"
        _remember(url, p.get("title", ""), body, body)
        out.append({"title": p.get("title"), "subreddit": p.get("subreddit"), "upvotes": p.get("score"),
                    "comments": p.get("num_comments"), "date": time.strftime("%Y-%m-%d", time.gmtime(p.get("created_utc", 0))),
                    "url": url, "text": (p.get("selftext") or "")[:600]})
    return out


@tool("hn_search", "Search Hacker News stories (no key). Shows what builders and buyers discuss and launch.",
      {"query": {"type": "string"}}, counts_as="searches_day", agents=SCOUT)
def hn_search(args, api):
    data = json.loads(_get("https://hn.algolia.com/api/v1/search?" + urllib.parse.urlencode({"query": args["query"], "hitsPerPage": 20})))
    out = []
    for h in data.get("hits", []):
        url = f"https://news.ycombinator.com/item?id={h['objectID']}"
        body = f"{h.get('title') or ''} {h.get('story_text') or ''} {h.get('comment_text') or ''}"
        _remember(url, h.get("title") or "", body, _text(body))
        out.append({"title": h.get("title") or _text(h.get("comment_text") or "")[:120], "points": h.get("points"),
                    "comments": h.get("num_comments"), "date": (h.get("created_at") or "")[:10], "url": url, "link": h.get("url")})
    return out


@tool("store_listing", "Read a marketplace listing and pull its numbers (Azure Marketplace, AppSource, AWS/GCP Marketplace, AppExchange, "
      "ServiceNow, Atlassian, Chrome Web Store, Edge Add-ons, VS Code, G2). Returns users/installs, rating, reviews and price text when shown.",
      {"url": {"type": "string"}}, counts_as="searches_day", agents=SCOUT)
def store_listing(args, api):
    page = fetch_page({"url": args["url"]}, api)
    if "error" in page:
        return page
    t = page["text"]
    grab = lambda pat: (re.search(pat, t, re.I) or [None, None])[1]
    return {"url": args["url"], "title": page["title"], "opened": page["opened"],
            "users": grab(r"([\d,.]+\s*[KM]?\+?)\s+(?:users|installs|downloads|customers)"),
            "rating": grab(r"(\d\.\d)\s*(?:out of 5|stars?|★|\()"),
            "reviews": grab(r"([\d,.]+\s*[KM]?)\s+(?:ratings|reviews)"),
            "price": grab(r"((?:\$|USD\s?)\d[\d,.]*\s*(?:/|per)\s*(?:user|month|mo|seat|year|tenant|hour)[^.]{0,40})"),
            "excerpt": t[:2500]}


# ---------------------------------------------------------------- report checks
def _num(x):
    try:
        return float(str(x).replace(",", "").replace("$", ""))
    except (TypeError, ValueError):
        return None


def _months_from_today(iso):
    try:
        d = datetime.strptime(str(iso)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None
    return (d.year - date.today().year) * 12 + d.month - date.today().month


def _words(s):
    return {w for w in re.findall(r"[a-z]{4,}", s.lower())} - {"with", "that", "from", "into", "their", "this", "your", "for"}


def similar_report(title, problem):
    """Return the slug of an existing report about the same idea, if any."""
    mine = _words(title + " " + problem)
    for f in (_dir() / "reports").glob("*.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        other = _words(r["title"] + " " + r["problem"])
        if mine and other and len(mine & other) / len(mine | other) > 0.55:
            return f.stem
    return None


def _check(r: dict) -> list:
    errs, seen = [], _fetched()
    price_age = float(os.getenv("PRICE_MAX_AGE_DAYS", "14"))
    ev_months = int(os.getenv("EVIDENCE_MAX_AGE_MONTHS", "18"))
    for k in ("title", "platform", "size", "problem", "target_buyer", "why_now", "why_now_date", "moat", "mvp_plan",
              "distribution", "risks", "proposal"):
        if not str(r.get(k, "")).strip():
            errs.append(f"missing '{k}'")
    if r.get("platform") not in PLATFORMS:
        errs.append(f"platform must be one of {list(PLATFORMS)}")
    if r.get("size") not in SIZES:
        errs.append(f"size must be one of {SIZES} (one_day = Coder can ship it in a day)")
    blob = " ".join(str(r.get(k, "")) for k in ("title", "problem", "target_buyer", "mvp_plan")).lower()
    hit = [b for b in BANNED if b in blob]
    if hit:
        errs.append(f"out of scope ({', '.join(hit)}). This lab builds advanced AI and enterprise software only.")
    m = _months_from_today(r.get("why_now_date", ""))
    if m is None:
        errs.append("why_now_date must be YYYY-MM-DD (the deadline, law date, retirement wave or change that makes this urgent)")
    elif m < -ev_months or m > 36:
        errs.append("why_now_date is too old or too far away to be urgent")

    def cited(item, label, max_days=None):
        u = item.get("url", "")
        if _norm(u) not in seen:
            errs.append(f"{label}: page not opened this session: {u}")
            return False
        if not quote_on_page(u, item.get("quote", "")):
            errs.append(f"{label}: quote not found on the page (copy it exactly, 12+ characters): {u}")
            return False
        age = _age_days(u)
        if max_days is not None and (age is None or age > max_days):
            errs.append(f"{label}: opened {(age or 0):.0f} days ago. Prices must be re-checked within {price_age:g} days: {u}")
            return False
        return True

    ev = r.get("evidence") or []
    good_ev = [e for e in ev if cited(e, "evidence")]
    for e in ev:
        mm = _months_from_today(e.get("date", ""))
        if mm is None:
            errs.append(f"evidence needs the date the source was published (YYYY-MM-DD, or the page's 'updated' date): {e.get('url')}")
        elif mm < -ev_months:
            errs.append(f"evidence is older than {ev_months} months: {e.get('url')}")
    if len(ev) < 5:
        errs.append("need at least 5 evidence items")
    if len({urllib.parse.urlsplit(e.get("url", "")).netloc.removeprefix("www.") for e in ev}) < 3:
        errs.append("evidence must come from at least 3 different websites")

    pe = r.get("pricing_evidence") or []
    if len(pe) < 2:
        errs.append("pricing_evidence: need 2+ current competitor or alternative prices "
                    "[{competitor, price_usd_month, unit, url, quote}] from pricing pages opened in the last "
                    f"{price_age:g} days")
    for p in pe:
        if cited(p, f"pricing_evidence {p.get('competitor', '?')}", price_age):
            n = _num(p.get("price_usd_month"))
            if n is None or not re.search(re.escape(f"{n:g}").replace(r"\.", r"[.,]?"), _squash(p.get("quote", "")).replace(",", "")):
                errs.append(f"pricing_evidence {p.get('competitor', '?')}: price_usd_month must appear in the quote")

    ce = r.get("cost_evidence") or {}
    if not ce:
        errs.append("cost_evidence: {url, quote, cost_per_customer_usd_month} from the model/cloud pricing page (opened in the "
                    f"last {price_age:g} days) used to estimate what one customer costs you to serve")
    else:
        cited(ce, "cost_evidence", price_age)

    comp = r.get("competitors") or []
    if len(comp) < 2:
        errs.append("need 2+ competitors or substitutes (Microsoft/Google built-ins count)")
    for c in comp:
        if c.get("url") and _norm(c["url"]) not in seen:
            errs.append(f"competitor page not opened: {c.get('url')}")

    pp = r.get("pricing_plan") or {}
    plans = pp.get("plans") or []
    if pp.get("model") not in ("per_user", "per_tenant", "per_site", "usage", "flat"):
        errs.append("pricing_plan.model must be per_user, per_tenant, per_site, usage or flat")
    if not plans:
        errs.append("pricing_plan.plans: at least one plan {name, price_usd_month, includes}")
    lead = _num((plans or [{}])[0].get("price_usd_month"))
    cost = _num(ce.get("cost_per_customer_usd_month"))
    if lead and cost is not None and lead > 0 and (lead - cost) / lead < 0.75:
        errs.append(f"margin too low: ${lead:g} price vs ${cost:g} cost. Keep gross margin at 75%+")
    comp_prices = sorted(x for x in (_num(p.get("price_usd_month")) for p in pe) if x)
    if lead and comp_prices:
        med = comp_prices[len(comp_prices) // 2]
        if lead > med * 1.25 and len(str(r.get("moat", ""))) < 120:
            errs.append(f"price ${lead:g} is well above competitors (median ${med:g}). Price at or below them, or explain the moat in detail")

    dt = r.get("demand_test") or {}
    if dt.get("type") not in ("none", "waitlist_signups", "replies", "pilot_yes", "paid_preorders"):
        errs.append("demand_test.type must be none, waitlist_signups, replies, pilot_yes or paid_preorders")
    if dt.get("type") != "none" and not isinstance(dt.get("threshold"), int):
        errs.append("demand_test.threshold must be a whole number (e.g. 10 signups, 5 replies, 3 pilot yeses)")
    if not str(dt.get("why", "")).strip():
        errs.append("demand_test.why: why this test fits this product")

    p = r.get("path_to_10k") or {}
    try:
        price, need = float(p["price_usd_month_per_customer"]), int(p["customers_needed"])
        if price <= 0 or need < math.ceil(10000 / price):
            errs.append(f"math: $10,000 / ${price:g} = {math.ceil(10000 / price)} paying customers, not {need}")
    except (KeyError, TypeError, ValueError):
        errs.append("path_to_10k needs price_usd_month_per_customer and customers_needed")
    if not str(p.get("how_to_reach", "")).strip():
        errs.append("path_to_10k.how_to_reach: where those customers come from, concretely")
    proposal = r.get("proposal")
    if not isinstance(proposal, dict):
        errs.append("proposal must be an object with build_case, marketing_plan, customer_plan, and profit_model")
    else:
        for key in ("build_case", "marketing_plan", "customer_plan", "profit_model"):
            if not proposal.get(key):
                errs.append(f"proposal missing '{key}'")
        profit = proposal.get("profit_model")
        if not isinstance(profit, dict):
            errs.append("proposal.profit_model must include numeric revenue and cost assumptions")
        else:
            nums = {k: profit.get(k) for k in ("monthly_revenue", "monthly_costs", "monthly_gross_profit", "gross_margin_pct")}
            for key, val in nums.items():
                if not isinstance(val, (int, float)):
                    errs.append(f"proposal.profit_model.{key} must be numeric")
            if isinstance(profit.get("customer_count"), int) and profit["customer_count"] <= 0:
                errs.append("proposal.profit_model.customer_count must be positive")
            if all(isinstance(v, (int, float)) for v in nums.values()):
                rev, cost, prof, margin = (nums["monthly_revenue"], nums["monthly_costs"],
                                            nums["monthly_gross_profit"], nums["gross_margin_pct"])
                if abs(prof - (rev - cost)) > max(1.0, 0.01 * abs(rev)):
                    errs.append(f"proposal.profit_model: monthly_gross_profit (${prof:g}) should be "
                                f"monthly_revenue - monthly_costs (${rev - cost:g})")
                if rev > 0 and abs(margin - 100 * prof / rev) > 1.5:
                    errs.append(f"proposal.profit_model: gross_margin_pct ({margin:g}) should be about "
                                f"{100 * prof / rev:.1f} (100 * monthly_gross_profit / monthly_revenue)")
    if not errs:
        dup = similar_report(r["title"], r["problem"])
        if dup:
            errs.append(f"duplicate of existing report '{dup}'. Research a different idea, or improve that one.")
    return errs


def scorecard(r) -> dict:
    """Computed by code, not by the agent."""
    m = _months_from_today(r.get("why_now_date", "")) or -99
    urgency = 20 if -6 <= m <= 24 else (12 if -12 <= m <= 30 else 5)
    ev = r.get("evidence") or []
    domains = len({urllib.parse.urlsplit(e.get("url", "")).netloc for e in ev})
    evidence = min(20, 3 * len(ev) + 2 * max(0, domains - 3))
    pay = min(20, 7 * len(r.get("pricing_evidence") or []))
    n = len(r.get("competitors") or [])
    competition = 10 if 2 <= n <= 6 else (5 if n <= 10 else 2)
    build = {"one_day": 10, "multi_day": 7, "enterprise_giant": 4}.get(r.get("size"), 0)
    channel = PLATFORMS.get(r.get("platform"), 0)
    if r.get("platform") in MICROSOFT_MARKETPLACE and r.get("azure_transactable"):
        channel = min(20, channel + 3)   # transactable offers count toward the $100k milestone
    total = urgency + evidence + pay + competition + build + channel
    return {"total": total, "urgency": urgency, "evidence": evidence, "willingness_to_pay": pay,
            "competition": competition, "buildability": build, "channel": channel}


def _md(r):
    p, sc, pp = r["path_to_10k"], r["score"], r["pricing_plan"]
    L = [f"# {r['title']}", "",
         f"**Score {sc['total']}/100** · urgency {sc['urgency']}/20 · evidence {sc['evidence']}/20 · willingness to pay {sc['willingness_to_pay']}/20 · "
         f"competition {sc['competition']}/10 · buildability {sc['buildability']}/10 · channel {sc['channel']}/20",
         f"**Platform:** {r['platform']} · **Size:** {r['size']} · **Status:** {r.get('status')} · **Researched:** {r.get('saved_at')}", "",
         "## The problem", r["problem"], "", "## Who pays", r["target_buyer"], "",
         f"## Why now ({r['why_now_date']})", r["why_now"], "", "## Why others can't copy it easily", r["moat"], "",
         "## Evidence of demand (every quote verified on the page)"]
    L += [f"{i}. **{e.get('claim', '')}**: “{e['quote']}” ({e['url']}, published {e.get('date', '?')})" for i, e in enumerate(r["evidence"], 1)]
    L += ["", "## Current prices (checked within the last 14 days)", "| Competitor | Price | Unit | Source |", "|---|---|---|---|"]
    L += [f"| {x.get('competitor')} | ${_num(x.get('price_usd_month')) or '?'}/mo | {x.get('unit', '')} | “{x['quote']}” ({x['url']}) |"
          for x in r["pricing_evidence"]]
    ce = r["cost_evidence"]
    L += ["", f"**Cost to serve one customer:** ~${ce.get('cost_per_customer_usd_month')}/mo, from “{ce.get('quote')}” ({ce.get('url')})", "",
          "## Our pricing", f"Model: {pp['model']} · Free trial: {pp.get('free_trial_days', 0)} days"]
    L += [f"- **{x.get('name')}**: ${x.get('price_usd_month')}/mo · {x.get('includes', '')}" for x in pp["plans"]]
    L += ["", "## Competitors", "| Name | Users / size | Price | Top complaint |", "|---|---|---|---|"]
    L += [f"| [{c.get('name')}]({c.get('url', '')}) | {c.get('users', '?')} | {c.get('price', '?')} | {c.get('top_complaint', '')} |" for c in r["competitors"]]
    dt = r["demand_test"]
    L += ["", "## Path to $10k/month",
          f"- ${float(p['price_usd_month_per_customer']):g}/month per customer → **{int(p['customers_needed'])} paying customers**",
          f"- How we reach them: {p['how_to_reach']}", "",
          f"## Demand test: {dt['type']}" + (f" · build after {dt.get('threshold')}" if dt["type"] != "none" else ""), dt.get("why", ""), "",
          "## MVP (what Coder builds first)", r["mvp_plan"], "", "## Distribution", r["distribution"], "",
          "## Risks and what would kill it", r["risks"]]
    if r.get("review"):
        rv = r["review"]
        L += ["", f"## Skeptic review: {rv['verdict']}", rv.get("summary", "")] + [f"- {k}" for k in rv.get("concerns", [])]
    proposal = r.get("proposal") or {}
    L += ["", "# Proposal", "", "## Why we should build it", proposal.get("build_case", "Not provided."),
          "", "## Marketing plan", proposal.get("marketing_plan", "Not provided."),
          "", "## Customer acquisition plan", proposal.get("customer_plan", "Not provided.")]
    profit = proposal.get("profit_model") or {}
    L += ["", "## Expected profit",
          f"- Customers: {profit.get('customer_count', 'not provided')}",
          f"- Monthly revenue: ${profit['monthly_revenue']:,.2f}" if isinstance(profit.get("monthly_revenue"), (int, float)) else f"- Monthly revenue: {profit.get('monthly_revenue', 'not provided')}",
          f"- Monthly costs: ${profit['monthly_costs']:,.2f}" if isinstance(profit.get("monthly_costs"), (int, float)) else f"- Monthly costs: {profit.get('monthly_costs', 'not provided')}",
          f"- Monthly gross profit: ${profit['monthly_gross_profit']:,.2f}" if isinstance(profit.get("monthly_gross_profit"), (int, float)) else f"- Monthly gross profit: {profit.get('monthly_gross_profit', 'not provided')}",
          f"- Gross margin: {profit.get('gross_margin_pct', 'not provided')}%", profit.get("assumptions", "")]
    if proposal.get("claude_review"):
        L += ["", "## Claude second opinion", proposal["claude_review"]]
    L += ["", "## What the owner must do", r.get("owner_steps") or "Create the marketplace publisher account and payment account (one time), then submit the listing."]
    return "\n".join(L)


def save_report(slug, r):
    d = _dir() / "reports"
    (d / f"{slug}.json").write_text(json.dumps(r, indent=2), encoding="utf-8")
    (d / f"{slug}.md").write_text(_md(r), encoding="utf-8")


def load_report(slug):
    f = _dir() / "reports" / f"{slug}.json"
    if not f.exists():
        raise FileNotFoundError(f"No report '{slug}'. Call list_opportunities.")
    return json.loads(f.read_text(encoding="utf-8"))


@tool("save_opportunity",
      "Save a finished opportunity report. REJECTED (with reasons) unless every quote is really on a page you opened, prices were "
      "checked in the last 14 days, the margin is 75%+, and the math works. Fix exactly what it says and call again.",
      {"report": {"type": "string", "description": "JSON object as text. Keys: title, platform, azure_transactable (true if billed through Microsoft's commercial marketplace), size (one_day|multi_day|enterprise_giant), "
                  "problem, target_buyer, why_now, why_now_date (YYYY-MM-DD), moat, evidence[{url,claim,quote,date}], "
                  "pricing_evidence[{competitor,price_usd_month,unit,url,quote}], cost_evidence{url,quote,cost_per_customer_usd_month}, "
                  "competitors[{name,url,users,price,top_complaint}], pricing_plan{model,free_trial_days,plans[{name,price_usd_month,includes}]}, "
                  "path_to_10k{price_usd_month_per_customer,customers_needed,how_to_reach}, demand_test{type,threshold,why}, "
                  "mvp_plan, distribution, risks, owner_steps, proposal{build_case,marketing_plan,customer_plan,profit_model{customer_count,monthly_revenue,monthly_costs,monthly_gross_profit,gross_margin_pct,assumptions},claude_review}"}},
      agents=["opportunity_scout"])
def save_opportunity(args, api):
    r = args["report"] if isinstance(args["report"], dict) else json.loads(args["report"])
    errs = _check(r)
    if errs:
        return {"saved": False, "fix_these": errs}
    slug = re.sub(r"[^a-z0-9]+", "-", r["title"].lower()).strip("-")[:60]
    r.update({"saved_at": time.strftime("%Y-%m-%d %H:%M"), "status": "researched", "score": scorecard(r),
              "history": [{"t": time.strftime("%Y-%m-%d %H:%M"), "status": "researched", "by": "opportunity_scout"}]})
    save_report(slug, r)
    return {"saved": True, "slug": slug, "score": r["score"]["total"], "next": "The skeptic reviews it before the owner sees it."}


@tool("list_opportunities", "List reports with status and score, best first.", {}, agents=SCOUT + ["product_builder", "product_seller"])
def list_opportunities(args, api):
    out = []
    for f in (_dir() / "reports").glob("*.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        out.append({"slug": f.stem, "title": r["title"], "platform": r.get("platform"), "size": r.get("size"),
                    "score": (r.get("score") or {}).get("total"), "status": r.get("status", "researched"),
                    "price": (r.get("path_to_10k") or {}).get("price_usd_month_per_customer"),
                    "landing_url": r.get("landing_url"), "saved_at": r.get("saved_at")})
    return sorted(out, key=lambda x: -(x["score"] or 0))


@tool("opportunity_brief", "Read one full report.", {"slug": {"type": "string"}}, agents=SCOUT + ["product_builder", "product_seller"])
def opportunity_brief(args, api):
    try:
        return load_report(args["slug"])
    except FileNotFoundError as e:
        return {"error": str(e)}
