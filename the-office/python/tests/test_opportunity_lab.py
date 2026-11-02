import importlib.util
import json
import pathlib
import sys
import time

import pytest

from office import config

PLUG = pathlib.Path(__file__).resolve().parents[1] / "plugins" / "opportunity-lab"


@pytest.fixture
def lab(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "WORKSPACE", tmp_path)
    for k in [k for k in sys.modules if k.startswith("office_plugin_opportunity_lab_")]:
        del sys.modules[k]
    mods = {}
    for name in ("research", "pipeline"):
        key = f"office_plugin_opportunity_lab_{name}"
        spec = importlib.util.spec_from_file_location(key, PLUG / f"{name}.py")
        m = importlib.util.module_from_spec(spec)
        sys.modules[key] = m
        spec.loader.exec_module(m)
        mods[name] = m
    return mods


class Api:
    def notify_owner(self, t):
        self.t = t


PAGES = {
    "https://a.com/1": "Utilities report: 40 percent of our senior engineers retire within five years and nobody has documented their work.",
    "https://b.com/2": "Job post: Knowledge Transfer Lead to capture expertise from retiring plant operators before 2027.",
    "https://c.com/3": "Thread: is there a tool that interviews retiring staff inside Teams and makes searchable notes?",
    "https://a.com/4": "Survey: 62 percent of manufacturers say retirement-driven knowledge loss is their top operational risk.",
    "https://b.com/5": "Review: our wiki never gets updated; experts leave and the knowledge leaves with them.",
    "https://comp1.com/pricing": "Team plan $20 per user per month, billed annually. Enterprise plan available.",
    "https://comp2.com/pricing": "Business plan $30 per user per month with SSO and audit logs.",
    "https://azure.com/openai-pricing": "GPT model input $0.40 per 1M tokens and output $1.60 per 1M tokens.",
}


def load_pages(R):
    for u, t in PAGES.items():
        R._remember(u, "t", t, t)


def good():
    ev = [("https://a.com/1", "40 percent of our senior engineers retire within five years"),
          ("https://b.com/2", "capture expertise from retiring plant operators"),
          ("https://c.com/3", "interviews retiring staff inside Teams"),
          ("https://a.com/4", "retirement-driven knowledge loss is their top operational risk"),
          ("https://b.com/5", "experts leave and the knowledge leaves with them")]
    return {"title": "Retiree Knowledge Capture for Teams", "platform": "azure_marketplace", "size": "multi_day",
            "problem": "Retiring experts take undocumented know-how with them.", "target_buyer": "HR and operations leaders at utilities",
            "why_now": "Retirement wave", "why_now_date": time.strftime("%Y-%m-%d"), "moat": "Graph + Entra integration, cited RAG and evals",
            "evidence": [{"url": u, "claim": "c", "quote": q, "date": time.strftime("%Y-%m-%d")} for u, q in ev],
            "pricing_evidence": [
                {"competitor": "Comp1", "price_usd_month": 20, "unit": "per user", "url": "https://comp1.com/pricing", "quote": "Team plan $20 per user per month"},
                {"competitor": "Comp2", "price_usd_month": 30, "unit": "per user", "url": "https://comp2.com/pricing", "quote": "Business plan $30 per user per month"}],
            "cost_evidence": {"url": "https://azure.com/openai-pricing", "quote": "input $0.40 per 1M tokens", "cost_per_customer_usd_month": 2},
            "competitors": [{"name": "Comp1", "url": "https://comp1.com/pricing"}, {"name": "Comp2", "url": "https://comp2.com/pricing"}],
            "pricing_plan": {"model": "per_user", "free_trial_days": 14, "plans": [{"name": "Team", "price_usd_month": 20, "includes": "x"}]},
            "path_to_10k": {"price_usd_month_per_customer": 2000, "customers_needed": 5, "how_to_reach": "Azure Marketplace + MSP partners"},
            "demand_test": {"type": "pilot_yes", "threshold": 3, "why": "enterprise buyers need a pilot"},
             "mvp_plan": "Teams app + Copilot agent", "distribution": "Azure Marketplace", "risks": "Microsoft builds it",
             "proposal": {"build_case": "Urgent retirement risk, Microsoft distribution, and a defensible Graph/RAG workflow justify the build.",
                          "marketing_plan": "Launch through Azure Marketplace, Microsoft partners, and a measured buyer education campaign.",
                          "customer_plan": "Find utilities with retirement-related job posts and approach HR/operations leaders with a three-customer pilot.",
                          "profit_model": {"customer_count": 5, "monthly_revenue": 10000, "monthly_costs": 2000,
                                           "monthly_gross_profit": 8000, "gross_margin_pct": 80,
                                           "assumptions": "Five customers at $2,000/month; $2,000 covers model, cloud, marketplace, support, and acquisition costs."}}}


def test_good_report_saves_and_scores(lab):
    R = lab["research"]; load_pages(R)
    assert R._check(good()) == []
    out = R.save_opportunity({"report": json.dumps(good())}, Api())
    assert out["saved"] and out["score"] > 60
    assert R.load_report(out["slug"])["status"] == "researched"


def test_rejects_fake_quote(lab):
    R = lab["research"]; load_pages(R)
    r = good(); r["evidence"][0]["quote"] = "90 percent of engineers retire next month"
    assert any("quote not found" in e for e in R._check(r))


def test_rejects_stale_prices(lab):
    R = lab["research"]; load_pages(R)
    d = R._fetched(); d[R._norm("https://comp1.com/pricing")]["t"] = time.time() - 30 * 86400
    (R._dir() / ".fetched.json").write_text(json.dumps(d))
    assert any("re-checked" in e for e in R._check(good()))


def test_rejects_low_margin_and_scope(lab):
    R = lab["research"]; load_pages(R)
    r = good(); r["cost_evidence"]["cost_per_customer_usd_month"] = 15
    assert any("margin" in e for e in R._check(r))
    r = good(); r["problem"] = "Shops need a website and social media posts"
    assert any("out of scope" in e for e in R._check(r))


def test_rejects_missing_proposal(lab):
    R = lab["research"]; load_pages(R)
    r = good(); del r["proposal"]
    assert any("proposal" in e for e in R._check(r))


def test_rejects_inconsistent_profit_math(lab):
    R = lab["research"]; load_pages(R)
    r = good(); r["proposal"]["profit_model"]["monthly_gross_profit"] = 500
    assert any("monthly_gross_profit" in e for e in R._check(r))
    r = good(); r["proposal"]["profit_model"]["gross_margin_pct"] = 10
    assert any("gross_margin_pct" in e for e in R._check(r))


def test_proposal_is_rendered(lab):
    R = lab["research"]; load_pages(R)
    out = R.save_opportunity({"report": json.dumps(good())}, Api())
    markdown = (R._dir() / "reports" / f"{out['slug']}.md").read_text(encoding="utf-8")
    assert "# Proposal" in markdown
    assert "## Marketing plan" in markdown
    assert "Monthly gross profit: $8,000.00" in markdown


def test_state_machine_owner_only_pick(lab):
    R, P = lab["research"], lab["pipeline"]; load_pages(R)
    slug = R.save_opportunity({"report": json.dumps(good())}, Api())["slug"]
    with pytest.raises(P.BadMove):
        P.move(slug, "picked", "opportunity_scout")
    P.move(slug, "reviewed", "opportunity_skeptic")
    with pytest.raises(P.BadMove):
        P.move(slug, "picked", "product_builder")
    assert P.owner_pick(slug)["status"] == "testing"
    assert P.owner_kill(slug, "test")["status"] == "killed"


def test_duplicate_rejected(lab):
    R = lab["research"]; load_pages(R)
    R.save_opportunity({"report": json.dumps(good())}, Api())
    assert any("duplicate" in e for e in R._check(good()))


def test_claude_review_is_advisory_only(lab):
    R, P = lab["research"], lab["pipeline"]; load_pages(R)
    slug = R.save_opportunity({"report": json.dumps(good())}, Api())["slug"]
    before = R.load_report(slug)["status"]
    r = P.set_claude_review(slug, "Agree on urgency; evidence for willingness to pay is thin.")
    assert r["proposal"]["claude_review"] == "Agree on urgency; evidence for willingness to pay is thin."
    assert r["status"] == before
    assert "## Claude second opinion" in (R._dir() / "reports" / f"{slug}.md").read_text(encoding="utf-8")


def test_milestone_tracking(lab):
    P = lab["pipeline"]
    assert P.milestone()["total_usd"] == 0
    ms = P.record_marketplace_sale("x", 2500)
    assert ms["total_usd"] == 2500 and ms["pct"] == 2.5


def test_stablecoin_checkout_is_dry_run_safe(lab):
    R = lab["research"]
    load_pages(R)
    slug = R.save_opportunity({"report": json.dumps(good())}, Api())["slug"]
    spec = importlib.util.spec_from_file_location("office_plugin_opportunity_lab_sell", PLUG / "sell.py")
    sell = importlib.util.module_from_spec(spec)
    sys.modules["office_plugin_opportunity_lab_sell"] = sell
    spec.loader.exec_module(sell)
    out = sell.create_checkout_session({"slug": slug, "stablecoin": True}, Api())
    assert out["dry_run"] is True
    assert out["stablecoin"] is True
    assert "checkout.stripe.com" in out["checkout_url"]


def test_stripe_webhook_verification_and_idempotency(lab, monkeypatch):
    import hashlib
    import hmac
    import json
    import time

    spec = importlib.util.spec_from_file_location("office_plugin_opportunity_lab_stripe_webhooks", PLUG / "stripe_webhooks.py")
    webhooks = importlib.util.module_from_spec(spec)
    sys.modules["office_plugin_opportunity_lab_stripe_webhooks"] = webhooks
    spec.loader.exec_module(webhooks)
    payload = json.dumps({"id": "evt_test_1", "type": "checkout.session.completed",
                          "data": {"object": {"metadata": {"slug": "test-product"}}}})
    timestamp = int(time.time())
    secret = "whsec_test"
    signed = f"{timestamp}.{payload}".encode()
    digest = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    signature = f"t={timestamp},v1={digest}"
    first = webhooks.handle_webhook(payload, signature, secret, now=timestamp)
    second = webhooks.handle_webhook(payload, signature, secret, now=timestamp)
    assert first["status"] == "checkout_completed"
    assert first["slug"] == "test-product"
    assert second["status"] == "duplicate"
    assert webhooks.handle_webhook(payload, "t=1,v1=bad", secret, now=timestamp)["ok"] is False
