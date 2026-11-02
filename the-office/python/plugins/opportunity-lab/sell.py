"""Opportunity Lab, part 3: build, publish and sell.

Coder:   deploy_landing (product page, with a waitlist form during the demand test), create_payment_link, mark_built
Seller:  products_to_sell, save_buyer (buyers or Microsoft/cloud partners and MSPs), draft_launch_posts
Closer:  emails them with the pilot / product / partner templates. Replies are read from the inbox (inbox.py).

.env:  NETLIFY_AUTH_TOKEN, STRIPE_SECRET_KEY (restricted: Products, Prices, Payment Links), SELLER_NAME, SELLER_ADDRESS,
       SELL_MAX_NEW_BUYERS_DAY=30, PARTNER_MARGIN_PCT=25
DRY_RUN=1: nothing is published, no Stripe objects are created, and every email goes to the outbox only."""
import importlib.util
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from office import config
from office.sdk import tool


def _load(name):
    key = f"office_plugin_opportunity_lab_{name}"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, __file__.replace("sell.py", f"{name}.py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


R, P = _load("research"), _load("pipeline")
BUILDER, SELLER = ["product_builder"], ["product_seller"]
PERSONAL = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com", "aol.com", "proton.me", "protonmail.com", "live.com"}


def _mvp_dir(slug):
    return config.WORKSPACE / "product_builder" / "mvp" / slug


def _http(method, url, headers=None, data=None, timeout=60):
    req = urllib.request.Request(url, method=method, headers=headers or {}, data=data)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{urllib.parse.urlsplit(url).netloc} said {e.code}: {e.read().decode()[:400]}")


def suppressed() -> set:
    f = R._dir() / ".suppressed.json"
    return set(json.loads(f.read_text())) if f.exists() else set()


def suppress(email):
    s = suppressed() | {email.lower()}
    (R._dir() / ".suppressed.json").write_text(json.dumps(sorted(s)))


# ---------------------------------------------------------------- Coder
@tool("build_queue", "What to build today: products approved for a full build or still being built, oldest pick first, "
      "plus products that need a demand-test page.", {}, agents=BUILDER)
def build_queue(args, api):
    q = [{"slug": s, "title": r["title"], "size": r["size"], "status": r["status"]} for s, r in P.by_status("approved_build", "building")]
    t = [{"slug": s, "title": r["title"], "needs": "product page with waitlist form"} for s, r in P.by_status("testing") if not r.get("landing_url")]
    return {"build": sorted(q, key=lambda x: x["status"] != "building"), "demand_test_pages": t}


@tool("start_build", "Mark a product as being built (call before you start writing code).", {"slug": {"type": "string"}}, agents=BUILDER)
def start_build(args, api):
    r = R.load_report(args["slug"])
    if r["status"] == "approved_build":
        P.move(args["slug"], "building", "product_builder")
    elif r["status"] != "building":
        return {"error": f"{args['slug']} is {r['status']}; only approved_build or building products can be built."}
    return {"ok": True, "workspace": f"mvp/{args['slug']}/", "size": r["size"]}


@tool("mark_built", "Mark a product built: code, tests and evals pass, product page deployed, payment link created. "
      "note: test + eval results and what the owner must submit to which marketplace.",
      {"slug": {"type": "string"}, "note": {"type": "string"}}, agents=BUILDER)
def mark_built(args, api):
    r = R.load_report(args["slug"])
    if not r.get("landing_url") and not config.DRY_RUN:
        return {"error": "Deploy the product page first (deploy_landing)."}
    P.move(args["slug"], "built", "product_builder", args["note"])
    api.notify_owner(f"Built: {r['title']}. Submit the listing (workspace/product_seller/listings/{args['slug']}.md), "
                     f"then press 'Listing is live' on /ideas. Notes: {args['note'][:300]}")
    return {"status": "built"}


@tool("deploy_landing", "Publish mvp/<slug>/landing/ (must contain index.html) to Netlify. Re-run to update. During a demand test the page "
      "must include <form name=\"waitlist\" method=\"POST\" data-netlify=\"true\"> with work email, company and role fields.",
      {"slug": {"type": "string"}}, agents=BUILDER)
def deploy_landing(args, api):
    slug = args["slug"]
    folder = _mvp_dir(slug) / "landing"
    if not (folder / "index.html").exists():
        return {"error": f"Write {folder.relative_to(config.WORKSPACE)}/index.html first."}
    r = R.load_report(slug)
    if r["status"] == "testing" and 'data-netlify="true"' not in (folder / "index.html").read_text():
        return {"error": 'During the demand test the page needs the waitlist form (data-netlify="true").'}
    if config.DRY_RUN:
        return {"dry_run": True, "would_deploy": str(folder), "note": "DRY_RUN=1, so nothing was published."}
    token = os.getenv("NETLIFY_AUTH_TOKEN")
    if not token:
        return {"error": "NETLIFY_AUTH_TOKEN is not set in .env"}
    H = {"Authorization": f"Bearer {token}"}
    if not r.get("netlify_site_id"):
        site = _http("POST", "https://api.netlify.com/api/v1/sites", {**H, "Content-Type": "application/json"},
                     json.dumps({"name": f"{slug[:40]}-{int(time.time()) % 100000}"}).encode())
        r["netlify_site_id"] = site["id"]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for p in folder.rglob("*"):
            if p.is_file():
                z.write(p, p.relative_to(folder))
    dep = _http("POST", f"https://api.netlify.com/api/v1/sites/{r['netlify_site_id']}/deploys",
                {**H, "Content-Type": "application/zip"}, buf.getvalue(), timeout=180)
    r["landing_url"] = dep.get("ssl_url") or dep.get("url") or f"https://{dep.get('subdomain', slug)}.netlify.app"
    R.save_report(slug, r)
    return {"landing_url": r["landing_url"]}


@tool("create_payment_link", "Create the Stripe subscription + payment link for the product's main plan (from pricing_plan). "
      "Use it for direct sales; marketplace sales are billed by the marketplace.",
      {"slug": {"type": "string"}}, agents=BUILDER)
def create_payment_link(args, api):
    r = R.load_report(args["slug"])
    plan = r["pricing_plan"]["plans"][0]
    if config.DRY_RUN:
        return {"dry_run": True, "payment_url": "https://buy.stripe.com/test_DRYRUN", "plan": plan}
    key = os.getenv("STRIPE_SECRET_KEY")
    if not key:
        return {"error": "STRIPE_SECRET_KEY is not set in .env"}
    H = {"Authorization": f"Bearer {key}", "Content-Type": "application/x-www-form-urlencoded"}
    enc = lambda d: urllib.parse.urlencode(d).encode()
    prod = _http("POST", "https://api.stripe.com/v1/products", H, enc({"name": f"{r['title']} · {plan['name']}", "metadata[slug]": args["slug"]}))
    price = _http("POST", "https://api.stripe.com/v1/prices", H, enc({"product": prod["id"], "currency": "usd",
                  "unit_amount": int(round(float(plan["price_usd_month"]) * 100)), "recurring[interval]": "month"}))
    body = {"line_items[0][price]": price["id"], "line_items[0][quantity]": 1}
    if r["pricing_plan"].get("model") == "per_user":
        body.update({"line_items[0][adjustable_quantity][enabled]": "true", "line_items[0][adjustable_quantity][minimum]": 1})
    days = int(r["pricing_plan"].get("free_trial_days") or 0)
    if days:
        body["subscription_data[trial_period_days]"] = days
    link = _http("POST", "https://api.stripe.com/v1/payment_links", H, enc(body))
    r.update({"payment_url": link["url"], "stripe_price_id": price["id"]})
    R.save_report(args["slug"], r)
    return {"payment_url": link["url"]}


@tool("create_checkout_session", "Create a Stripe Checkout subscription session for the product's main plan. "
      "Stablecoin mode uses Stripe Checkout's stablecoin payment method and requires Stripe approval; "
      "the browser never supplies the price or currency.",
      {"slug": {"type": "string"}, "stablecoin": {"type": "boolean"}}, agents=BUILDER)
def create_checkout_session(args, api):
    r = R.load_report(args["slug"])
    plan = r["pricing_plan"]["plans"][0]
    stablecoin = bool(args.get("stablecoin", False))
    if config.DRY_RUN:
        return {"dry_run": True, "checkout_url": "https://checkout.stripe.com/test_DRYRUN",
                "stablecoin": stablecoin, "plan": plan}
    key = os.getenv("STRIPE_SECRET_KEY")
    if not key:
        return {"error": "STRIPE_SECRET_KEY is not set in .env"}
    H = {"Authorization": f"Bearer {key}", "Content-Type": "application/x-www-form-urlencoded"}
    enc = lambda d: urllib.parse.urlencode(d).encode()
    prod = _http("POST", "https://api.stripe.com/v1/products", H,
                  enc({"name": f"{r['title']} · {plan['name']}", "metadata[slug]": args["slug"]}))
    price = _http("POST", "https://api.stripe.com/v1/prices", H, enc({
        "product": prod["id"], "currency": "usd",
        "unit_amount": int(round(float(plan["price_usd_month"]) * 100)),
        "recurring[interval]": "month"}))
    body = {"mode": "subscription", "line_items[0][price]": price["id"],
            "line_items[0][quantity]": 1, "success_url": r.get("success_url", "{CHECKOUT_SESSION_ID}"),
            "cancel_url": r.get("cancel_url", "{CHECKOUT_SESSION_ID}")}
    if stablecoin:
        body["payment_method_types[0]"] = "crypto"
    if r["pricing_plan"].get("model") == "per_user":
        body.update({"line_items[0][adjustable_quantity][enabled]": "true",
                     "line_items[0][adjustable_quantity][minimum]": 1})
    days = int(r["pricing_plan"].get("free_trial_days") or 0)
    if days:
        body["subscription_data[trial_period_days]"] = days
    session = _http("POST", "https://api.stripe.com/v1/checkout/sessions", H, enc(body))
    r.update({"checkout_url": session["url"], "stripe_price_id": price["id"],
              "stripe_checkout_session_id": session["id"], "stablecoin_checkout": stablecoin})
    R.save_report(args["slug"], r)
    return {"checkout_url": session["url"], "stablecoin": stablecoin}


# ---------------------------------------------------------------- Seller
@tool("products_to_sell", "Products to find buyers for: demand tests (invite to a pilot, no payment link) and built/listed products.",
      {}, agents=SELLER)
def products_to_sell(args, api):
    out = []
    for s, r in P.by_status("testing", "built", "listed", "selling"):
        if r.get("landing_url") or config.DRY_RUN:
            out.append({"slug": s, "title": r["title"], "stage": "pilot" if r["status"] == "testing" else "sell",
                        "platform": r["platform"], "target_buyer": r["target_buyer"], "problem": r["problem"],
                        "landing_url": r.get("landing_url"), "listing_url": r.get("listing_url"),
                        "plans": r["pricing_plan"]["plans"], "how_to_reach": r["path_to_10k"]["how_to_reach"]})
    return out or {"note": "Nothing to sell yet."}


def _today_count():
    f = R._dir() / ".buyers_today.json"
    d = json.loads(f.read_text()) if f.exists() else {}
    return f, d, d.get(time.strftime("%Y-%m-%d"), 0)


@tool("save_buyer",
      "Line up one company for the Closer. kind 'buyer' = a company with the problem; kind 'partner' = a Microsoft/AWS/Google partner, "
      "MSP or reseller who could resell it to many clients. Rules: source_url is a page you opened that shows the fit; the email must "
      "appear on a page you opened; business addresses only; contact_name = a real person's name from the page, or '' if none.",
      {"slug": {"type": "string"}, "kind": {"type": "string", "enum": ["buyer", "partner"]}, "company": {"type": "string"},
       "contact_name": {"type": "string"}, "email": {"type": "string"}, "source_url": {"type": "string"}, "why_fit": {"type": "string"}},
      agents=SELLER)
def save_buyer(args, api):
    r = R.load_report(args["slug"])
    if r["status"] not in ("testing", "built", "listed", "selling"):
        return {"error": "Only products from products_to_sell."}
    seen = R._fetched()
    if R._norm(args["source_url"]) not in seen:
        return {"error": "source_url wasn't opened. Open it with fetch_page first."}
    email = args["email"].strip().lower()
    if email not in {e for v in seen.values() for e in v.get("emails", [])}:
        return {"error": "That email wasn't on any page you opened. Never guess emails."}
    if email.split("@")[-1] in PERSONAL:
        return {"error": "Personal address. Business addresses only."}
    if email in suppressed():
        return {"error": "This address asked not to be contacted."}
    f, d, n = _today_count()
    cap = int(os.getenv("SELL_MAX_NEW_BUYERS_DAY", "30"))
    if n >= cap:
        return {"error": f"Daily cap reached ({cap}). Stop for today."}
    plan = r["pricing_plan"]["plans"][0]
    track = "partner" if args["kind"] == "partner" else ("pilot" if r["status"] == "testing" else "product")
    contact = args.get("contact_name", "").strip()
    deal = api.save_lead(args["company"], contact, email=email, channel="Email", value=float(plan["price_usd_month"]) * 12,
                         score=80, track=track, product=args["slug"], source=args["source_url"], kind=args["kind"],
                         vars={"product": r["title"], "problem": r["problem"].split(".")[0], "why_fit": args["why_fit"],
                               "landing_url": r.get("landing_url") or "", "listing_url": r.get("listing_url") or r.get("landing_url") or "",
                               "payment_link": r.get("payment_url") or r.get("listing_url") or r.get("landing_url") or "",
                               "price": f"${float(plan['price_usd_month']):g}/month ({plan['name']})",
                               "partner_margin": os.getenv("PARTNER_MARGIN_PCT", "25") + "%",
                               "sender_name": os.getenv("SELLER_NAME", "ADD SELLER_NAME"),
                               "sender_address": os.getenv("SELLER_ADDRESS", "ADD SELLER_ADDRESS")})
    d[time.strftime("%Y-%m-%d")] = n + 1
    f.write_text(json.dumps(d))
    if r["status"] in ("built", "listed"):
        try:
            P.move(args["slug"], "selling", "product_seller") if r["status"] == "listed" else None
        except P.BadMove:
            pass
    return {"saved": bool(deal), "track": track, "today": n + 1, "cap": cap}


@tool("draft_launch_posts", "Draft posts for the owner to publish (agents never post to Reddit or communities themselves; that breaks their "
      "rules). posts: [{channel: linkedin|x|blog|reddit|tech_community|email, where (e.g. r/sysadmin, Microsoft Tech Community), title, body}].",
      {"slug": {"type": "string"}, "posts": {"type": "array", "items": {"type": "object", "properties": {
          "channel": {"type": "string", "enum": ["linkedin", "x", "blog", "reddit", "tech_community", "email"]}, "where": {"type": "string"},
          "title": {"type": "string"}, "body": {"type": "string"}}, "required": ["channel", "where", "title", "body"], "additionalProperties": False}}},
      agents=SELLER)
def draft_launch_posts(args, api):
    r = R.load_report(args["slug"])
    lines = [f"# Posts for {r['title']}", ""]
    for p in args["posts"][:12]:
        ch = p["channel"] if p["channel"] in ("linkedin", "x", "blog", "email") else "social"
        api.create_campaign(f"{r['title']} · {p['where']}", ch, p["title"], p["body"], 0, None)
        lines += [f"## {p['channel']} · {p['where']}", f"**{p['title']}**", "", p["body"], ""]
    path = api.write_file("product_seller", f"posts/{args['slug']}.md", "\n".join(lines))
    return {"drafts": len(args["posts"][:12]), "file": path}
