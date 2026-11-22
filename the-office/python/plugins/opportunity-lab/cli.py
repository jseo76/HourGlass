"""Opportunity Lab from the command line (the owner normally uses https://<office>/ideas instead).

  cli.py scout ["research area"]     research one area (default: next line of briefs.txt)
  cli.py review                      the Skeptic attacks every new report
  cli.py ideas                       what's waiting for you
  cli.py pick <slug> [--skip-test] [--test replies --threshold 5]
  cli.py listed <slug> <listing-url> the marketplace listing is live
  cli.py kill <slug> "reason"
  cli.py claude-review <slug> "text"  attach Claude's advisory second opinion to the proposal
  cli.py build-next                  Coder: demand-test pages, then one build per day (giants continue)
  cli.py sell                        Seller: listings, partners, buyers, post drafts
  cli.py sale <slug> <usd> ["note"]  record Microsoft marketplace revenue (Partner Center → Payouts)
  cli.py milestone                   progress toward the $100k Azure Marketplace milestone
  cli.py inbox | tests | reprice | digest
  cli.py hourly                      scout + review         (cron: ideas all day)
  cli.py daily                       inbox, tests, build, sell, prices, digest  (cron: once a day)"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from office import events  # noqa: E402
from office.agents import AgentRunner  # noqa: E402
from office.hub import Hub  # noqa: E402
from office.plugins import manager  # noqa: E402


def mod(name):
    return manager.discover()["opportunity-lab"].module(name)


def next_brief():
    briefs = [b.strip() for b in (HERE / "briefs.txt").read_text().splitlines() if b.strip() and not b.startswith("#")]
    state = HERE / ".brief_index"
    i = int(state.read_text()) if state.exists() else 0
    state.write_text(str((i + 1) % len(briefs)))
    return briefs[i % len(briefs)]


def run(agent, hub, task, turns):
    print(f"\n=== {agent} ===")
    print(AgentRunner(agent, hub=hub).run(task, max_turns=turns))


BUILD = ("Call build_queue.\n"
         "A) For each item in demand_test_pages: read opportunity_brief, write mvp/<slug>/landing/index.html (one self-contained page, inline CSS): "
         "the problem, how it will work, who it's for, security and data handling, planned pricing, and a pilot signup "
         "<form name=\"waitlist\" method=\"POST\" data-netlify=\"true\"> with work email, company, role and 'what would you use it for'. "
         "Then deploy_landing. No code product yet.\n"
         "B) Then take the FIRST item in 'build' only. start_build(slug). Read opportunity_brief and the existing files in mvp/<slug>/ "
         "(continue them if this is a multi-day build). Build production-grade enterprise software: complete working code (e.g. Teams/M365 app "
         "manifest, Copilot agent or Graph connector, multi-tenant Entra ID auth, Azure OpenAI/Foundry or Bedrock/Vertex calls, RAG with citations, "
         "Azure Marketplace SaaS fulfillment API v2 for marketplace offers, AWS/GCP marketplace metering if relevant), least-privilege permissions, "
         "no secrets in code, an eval set of 20+ questions with a scoring script, unit tests, and a README with exact deploy + marketplace-publish steps. "
         "No placeholders or TODOs. Update the product page (pricing, Start trial / Buy button), create_payment_link, deploy_landing.\n"
         "   - size one_day: finish today and mark_built with test + eval results.\n"
         "   - multi_day / enterprise_giant: do as much as you can, write mvp/<slug>/PROGRESS.md (done, next, blockers), and only mark_built when it's complete.\n"
         "List the files you wrote at the end.")


def main():
    ap = argparse.ArgumentParser()
    s = ap.add_subparsers(dest="cmd", required=True)
    sc = s.add_parser("scout"); sc.add_argument("brief", nargs="?"); sc.add_argument("--turns", type=int, default=70)
    s.add_parser("review"); s.add_parser("ideas"); s.add_parser("digest")
    pk = s.add_parser("pick"); pk.add_argument("slug"); pk.add_argument("--skip-test", action="store_true")
    pk.add_argument("--test", choices=["waitlist_signups", "replies", "pilot_yes", "paid_preorders"]); pk.add_argument("--threshold", type=int)
    ls = s.add_parser("listed"); ls.add_argument("slug"); ls.add_argument("url")
    kl = s.add_parser("kill"); kl.add_argument("slug"); kl.add_argument("reason")
    cr = s.add_parser("claude-review"); cr.add_argument("slug"); cr.add_argument("text")
    sa = s.add_parser("sale"); sa.add_argument("slug"); sa.add_argument("usd", type=float); sa.add_argument("note", nargs="?", default="")
    s.add_parser("milestone")
    for c in ("build-next", "sell", "inbox", "tests", "reprice", "hourly", "daily"):
        s.add_parser(c)
    x = ap.parse_args()
    hub = Hub()
    manager.load(hub)
    P, I = mod("pipeline"), mod("inbox")
        # The Watchdog notifier was removed; route alerts to the outbox so they stay visible.
    # The Watchdog notifier was removed; route alerts to the outbox so they stay visible.
    from office.adapters import _log

    def notify(text):
        _log("owner_alert", {"text": str(text)})
        print("[ALERT]", text)
        b = brief or next_brief()
        run("opportunity_scout", hub, f"Research area: {b}\nCheck at least 6 specific ideas. Save every one you'd bet on; kill the rest with a reason.", turns)

    def review():
        if P.by_status("researched"):
            run("opportunity_skeptic", hub, "Call reports_to_review and review every report.", 60)

    def daily():
        print(json.dumps({"inbox": I.check_inbox(hub, notify), "tests": P.check_tests(hub, notify)}, indent=2, default=str))
        run("product_builder", hub, BUILD, 150)
        run("product_seller", hub, "Call products_to_sell and work through every product until the daily cap.", 80)
        P.reprice(notify)
        notify(P.digest())

    if x.cmd == "scout":
        scout(x.brief, x.turns)
    elif x.cmd == "review":
        review()
    elif x.cmd in ("ideas", "digest"):
        print(P.digest())
    elif x.cmd == "pick":
        r = P.owner_pick(x.slug, x.skip_test, x.test, x.threshold)
        print(f"{x.slug}: {r['status']}")
    elif x.cmd == "listed":
        print(P.owner_listed(x.slug, x.url)["status"])
    elif x.cmd == "kill":
        print(P.owner_kill(x.slug, x.reason)["status"])
    elif x.cmd == "claude-review":
        print(P.set_claude_review(x.slug, x.text)["proposal"]["claude_review"])
    elif x.cmd == "sale":
        print(json.dumps(P.record_marketplace_sale(x.slug, x.usd, x.note), indent=2))
    elif x.cmd == "milestone":
        print(json.dumps(P.milestone(), indent=2))
    elif x.cmd == "build-next":
        run("product_builder", hub, BUILD, 150)
    elif x.cmd == "sell":
        run("product_seller", hub, "Call products_to_sell and work through every product until the daily cap.", 80)
    elif x.cmd == "inbox":
        print(I.check_inbox(hub, notify))
    elif x.cmd == "tests":
        print(json.dumps(P.check_tests(hub, notify), indent=2))
    elif x.cmd == "reprice":
        print("\n".join(P.reprice(notify)) or "No price pages changed.")
    elif x.cmd == "hourly":
        scout()
        review()
    elif x.cmd == "daily":
        daily()
    events.flush()


if __name__ == "__main__":
    main()
