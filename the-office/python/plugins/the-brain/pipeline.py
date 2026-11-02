"""Opportunity Lab, part 2: the pipeline, as an explicit state machine.

researched -> reviewed | killed               (Skeptic tries to kill every idea)
reviewed   -> picked | killed                 (the OWNER picks; nothing is built without that)
picked     -> testing | approved_build        (demand test, or skip it when the owner says so)
testing    -> approved_build | paused         (enough real signals, or not)
approved_build -> building -> built           (one_day products: one per day; giants take several days)
built      -> listed -> selling               (owner submits the marketplace listing; Seller sells)
selling    -> paused | killed
Any state  -> killed (owner)"""
import html
import json
import os
import sys
import time
import importlib.util
import urllib.request

from office import config
from office.sdk import tool


def _research():
    key = "office_plugin_the_brain_research"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, __file__.replace("pipeline.py", "research.py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


R = _research()

FLOW = {
    "researched": {"reviewed", "killed"},
    "reviewed": {"picked", "killed"},
    "picked": {"testing", "approved_build", "killed"},
    "testing": {"approved_build", "paused", "killed"},
    "approved_build": {"building", "killed"},
    "building": {"building", "built", "paused", "killed"},
    "built": {"listed", "testing", "killed"},
    "listed": {"selling", "killed"},
    "selling": {"selling", "paused", "killed"},
    "paused": {"picked", "testing", "selling", "killed"},
    "killed": set(),
}
OWNER_ONLY = {("reviewed", "picked"), ("built", "listed")}


class BadMove(Exception):
    pass


def move(slug, new, by, note=""):
    r = R.load_report(slug)
    old = r.get("status", "researched")
    if new not in FLOW.get(old, set()):
        raise BadMove(f"'{slug}' is {old}; it can't go to {new}. Allowed: {sorted(FLOW.get(old, set()))}")
    if (old, new) in OWNER_ONLY and by != "owner":
        raise BadMove(f"Only the owner can move {old} -> {new}.")
    r["status"] = new
    r.setdefault("history", []).append({"t": time.strftime("%Y-%m-%d %H:%M"), "status": new, "by": by, "note": note})
    R.save_report(slug, r)
    return r


def by_status(*statuses):
    out = []
    for f in (R._dir() / "reports").glob("*.json"):
        r = json.loads(f.read_text())
        if r.get("status") in statuses:
            out.append((f.stem, r))
    return sorted(out, key=lambda x: -(x[1].get("score") or {}).get("total", 0))


# ---------------------------------------------------------------- skeptic
@tool("reports_to_review", "Reports waiting for the skeptic review.", {}, agents=["opportunity_skeptic"])
def reports_to_review(args, api):
    return [{"slug": s, "title": r["title"], "platform": r["platform"], "score": r["score"]["total"]} for s, r in by_status("researched")]


@tool("submit_review",
      "Your verdict on one report after trying hard to kill it. verdict 'pass' or 'kill'. concerns: specific findings, each with a URL "
      "you opened. Kill it if: Microsoft/Google/AWS already ships it free or bundled, competitors already do it well and cheaply, "
      "the evidence is weak or old, prices are wrong, or it needs a big sales team.",
      {"slug": {"type": "string"}, "verdict": {"type": "string", "enum": ["pass", "kill"]}, "summary": {"type": "string"},
       "concerns": {"type": "array", "items": {"type": "string"}}, "checked_urls": {"type": "array", "items": {"type": "string"}}},
      agents=["opportunity_skeptic"])
def submit_review(args, api):
    seen = R._fetched()
    opened = [u for u in args.get("checked_urls") or [] if R._norm(u) in seen]
    if len(opened) < 3:
        return {"error": "Open at least 3 pages yourself (look for free built-ins, cheaper competitors, bad reviews) and list them in checked_urls."}
    r = R.load_report(args["slug"])
    r["review"] = {"verdict": args["verdict"], "summary": args["summary"], "concerns": args.get("concerns") or [],
                   "checked_urls": opened, "t": time.strftime("%Y-%m-%d %H:%M")}
    R.save_report(args["slug"], r)
    move(args["slug"], "reviewed" if args["verdict"] == "pass" else "killed", "opportunity_skeptic", args["summary"])
    if args["verdict"] == "pass":
        _brief_for_roxy(args["slug"], r, api)
    return {"slug": args["slug"], "status": "reviewed" if args["verdict"] == "pass" else "killed"}


NL = chr(10)


def _brief_for_roxy(slug, r, api):
    """An idea that survived the Skeptic goes to Roxy as a one-page brief. She recommends; the owner decides."""
    rev = r.get("review") or {}
    sc = r.get("score") or {}
    lines = [f"# {r.get('title', slug)}", "",
             f"Platform: {r.get('platform', '?')}  |  Size: {r.get('size', '?')}  |  Score (calculated by code): {sc.get('total', '?')}/100", "",
             "## Skeptic's verdict: PASS", rev.get("summary", ""), "", "## Concerns the Skeptic raised"]
    lines += [f"- {c}" for c in rev.get("concerns", [])] or ["- none recorded"]
    lines += ["", "## Pages the Skeptic opened"] + [f"- {u}" for u in rev.get("checked_urls", [])]
    lines += ["", "## For Roxy", "Recommend pursue, park or drop, using real numbers only. The owner makes the call; nothing is built until the owner picks it."]
    api.write_file("roxy", f"briefs/{slug}.md", NL.join(lines))
    api.notify_owner(f"The Brain: '{r.get('title', slug)}' passed the Skeptic and is with Roxy for a recommendation (workspace/roxy/briefs/{slug}.md).")


# ---------------------------------------------------------------- owner actions (server + CLI)
def owner_pick(slug, skip_test=False, test_type=None, threshold=None, note=""):
    r = move(slug, "picked", "owner", note)
    dt = r.get("demand_test") or {"type": "none"}
    if test_type:
        dt = {**dt, "type": test_type, "threshold": int(threshold or dt.get("threshold") or 5), "why": dt.get("why", "") + " (owner set)"}
    r["demand_test"], r["picked_at"] = dt, time.time()
    R.save_report(slug, r)
    if skip_test or dt.get("type") == "none":
        return move(slug, "approved_build", "owner", "build without a demand test")
    return move(slug, "testing", "owner", f"demand test: {dt['type']} ≥ {dt.get('threshold')}")


def owner_listed(slug, listing_url):
    r = move(slug, "listed", "owner", listing_url)
    r["listing_url"] = listing_url
    R.save_report(slug, r)
    return move(slug, "selling", "owner", "listing live")


def owner_kill(slug, reason):
    return move(slug, "killed", "owner", reason)


def set_claude_review(slug, text):
    """Attach Claude's advisory second opinion to a report's proposal. Advisory only: never changes status or score."""
    r = R.load_report(slug)
    r.setdefault("proposal", {})["claude_review"] = text
    R.save_report(slug, r)
    return r


# ---------------------------------------------------------------- demand test signals
def _netlify_submissions(r):
    token, site = os.getenv("NETLIFY_AUTH_TOKEN"), r.get("netlify_site_id")
    if not (token and site):
        return 0
    req = urllib.request.Request(f"https://api.netlify.com/api/v1/sites/{site}/submissions?per_page=100",
                                 headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return len(json.loads(resp.read()))
    except Exception:
        return 0


def signals(slug, hub):
    r = R.load_report(slug)
    deals = [d for d in hub.closer.snapshot()["deals"] if d.get("product") == slug]
    return {"waitlist_signups": _netlify_submissions(r),
            "replies": sum(1 for d in deals if d["stage"] in ("replied", "negotiating", "won")),
            "pilot_yes": sum(1 for d in deals if d.get("interest") == "pilot_yes"),
            "paid_preorders": sum(1 for d in deals if d["stage"] == "won"),
            "contacted": sum(1 for d in deals if d["stage"] != "new")}


def check_tests(hub, notify=print):
    out = []
    for slug, r in by_status("testing"):
        dt, sig = r["demand_test"], signals(slug, hub)
        have, need = sig.get(dt["type"], 0), int(dt.get("threshold") or 1)
        r["signals"] = {**sig, "checked": time.strftime("%Y-%m-%d %H:%M")}
        R.save_report(slug, r)
        if have >= need:
            move(slug, "approved_build", "pipeline", f"demand test passed: {have} {dt['type']}")
            notify(f"Demand test PASSED for {r['title']}: {have} {dt['type']} (needed {need}). Coder builds it next.")
        elif sig["contacted"] >= int(os.getenv("TEST_GIVE_UP_AFTER", "80")):
            move(slug, "paused", "pipeline", f"only {have}/{need} {dt['type']} after {sig['contacted']} contacts")
            notify(f"Demand test paused for {r['title']}: {have}/{need} {dt['type']} after {sig['contacted']} contacts.")
        out.append({"slug": slug, "have": have, "need": need, **sig})
    return out


# ---------------------------------------------------------------- re-check prices
def reprice(notify=print):
    """Re-open every competitor price page for live products; flag any quote that changed."""
    changed = []
    for slug, r in by_status("reviewed", "picked", "testing", "approved_build", "building", "built", "listed", "selling"):
        for p in r.get("pricing_evidence") or []:
            try:
                raw = R._get(p["url"])
                R._remember(p["url"], "", raw)
            except Exception:
                continue
            if not R.quote_on_page(p["url"], p["quote"]):
                changed.append(f"{r['title']}: {p['competitor']} price page changed ({p['url']})")
    for c in changed:
        notify("PRICE CHECK: " + c + ". Re-check our pricing.")
    return changed


# ---------------------------------------------------------------- owner digest + ideas page
MILESTONE_USD = float(os.getenv("AZURE_MILESTONE_USD", "100000"))


def marketplace_sales_file():
    return R._dir() / "marketplace_sales.json"


def record_marketplace_sale(slug, amount_usd, note=""):
    """Owner records Microsoft marketplace revenue (from Partner Center → Payouts) so progress is tracked."""
    f = marketplace_sales_file()
    d = json.loads(f.read_text()) if f.exists() else []
    d.append({"t": time.strftime("%Y-%m-%d"), "slug": slug, "usd": float(amount_usd), "note": note})
    f.write_text(json.dumps(d, indent=2))
    return milestone()


def milestone():
    f = marketplace_sales_file()
    d = json.loads(f.read_text()) if f.exists() else []
    total = sum(x["usd"] for x in d)
    return {"total_usd": round(total, 2), "goal_usd": MILESTONE_USD, "pct": round(100 * total / MILESTONE_USD, 1),
            "remaining_usd": round(max(0, MILESTONE_USD - total), 2)}


def digest():
    new = by_status("reviewed")
    ms = milestone()
    lines = [f"Azure Marketplace milestone: ${ms['total_usd']:,.0f} of ${ms['goal_usd']:,.0f} ({ms['pct']}%)",
             f"Ideas waiting for you: {len(new)}"]
    lines += [f"- {r['score']['total']}/100 · {r['title']} · {r['platform']} · ${r['path_to_10k']['price_usd_month_per_customer']}/mo · {s}"
              for s, r in new[:10]]
    for st in ("testing", "building", "built", "selling"):
        items = by_status(st)
        if items:
            lines.append(f"{st}: " + ", ".join(r["title"] for _, r in items))
    return "\n".join(lines)


def ideas_html():
    rows = []
    for st in ("reviewed", "testing", "approved_build", "building", "built", "listed", "selling", "paused", "researched", "killed"):
        for slug, r in by_status(st):
            sc, dt = r.get("score") or {}, r.get("demand_test") or {}
            profit = (r.get("proposal") or {}).get("profit_model") or {}
            acts = ""
            if st == "reviewed":
                acts = (f"<button onclick=\"act('{slug}','pick')\">Pick</button> "
                        f"<button onclick=\"act('{slug}','pick-skip')\">Pick, skip test</button> ")
            if st == "built":
                acts = f"<button onclick=\"act('{slug}','listed')\">Listing is live</button> "
            if st != "killed":
                acts += f"<button onclick=\"act('{slug}','kill')\">Kill</button>"
            rows.append(f"<tr><td><b>{sc.get('total', '?')}</b></td><td><a href='/ideas/{slug}'>{html.escape(r['title'])}</a>"
                        f"<div style='color:#667;font-size:12px'>{html.escape(r.get('platform', ''))} · {r.get('size', '')} · "
                        f"test: {dt.get('type', '?')} {dt.get('threshold', '')}"
                        + (f" · est. profit ${profit['monthly_gross_profit']:,.0f}/mo" if isinstance(profit.get("monthly_gross_profit"), (int, float)) else "")
                        + "</div></td>"
                        f"<td>${r.get('path_to_10k', {}).get('price_usd_month_per_customer', '?')}/mo</td><td>{st}</td><td>{acts}</td></tr>")
    return ("<!doctype html><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>The Brain</title>"
            "<body style='font-family:system-ui,sans-serif;margin:24px;color:#223;max-width:1100px'>"
            "<p style='font-size:13px;color:#667'><a href='/'>The Docket</a> · <a href='/lobby'>The Lab</a> · <a href='/counsel'>Chambers</a> · The Brain</p><h1 style='font-weight:600'>The Brain</h1>" + _milestone_bar() + "<p style='color:#667'>Scores are calculated by code, not by the agents. "
            "Every quote was checked on its page; prices were checked within 14 days.</p>"
            "<p>Owner password: <input id='pw' type='password' style='padding:6px'></p>"
            "<table cellpadding='8' style='border-collapse:collapse;width:100%'><tr style='text-align:left;border-bottom:1px solid #ccd'>"
            "<th>Score</th><th>Idea</th><th>Price</th><th>Status</th><th></th></tr>" + "".join(rows) + "</table>"
            "<script>async function act(s,a){let body={password:document.getElementById('pw').value};"
            "if(a==='listed'){body.listing_url=prompt('Marketplace listing URL');if(!body.listing_url)return;}"
            "if(a==='kill'){body.reason=prompt('Why kill it?')||'owner';}"
            "if(a==='pick-skip'){body.skip_test=true;a='pick';}"
            "const r=await fetch('/api/ideas/'+s+'/'+a,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});"
            "const j=await r.json();if(!r.ok){alert(j.error||j.detail||'Failed');return;}location.reload();}</script></body>")


def _milestone_bar():
    ms = milestone()
    return (f"<div style='margin:8px 0 18px'><div style='font-size:13px;color:#445'>Azure Marketplace milestone: "
            f"<b>${ms['total_usd']:,.0f}</b> of ${ms['goal_usd']:,.0f} ({ms['pct']}%)</div>"
            f"<div style='height:8px;background:#e6e9ef;border-radius:4px;margin-top:6px'><div style='height:8px;width:{min(100, ms['pct'])}%;"
            f"background:#0078d4;border-radius:4px'></div></div></div>")


def idea_page(slug):
    md = (R._dir() / "reports" / f"{slug}.md").read_text(encoding="utf-8")
    return ("<!doctype html><meta charset='utf-8'><body style='font-family:system-ui,sans-serif;margin:24px;max-width:900px;color:#223'>"
            "<p><a href='/ideas'>← All ideas</a></p><pre style='white-space:pre-wrap;font:14px/1.55 system-ui'>" + html.escape(md) + "</pre></body>")
