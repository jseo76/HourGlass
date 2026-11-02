"""Demo data so a dry-run night has something to do: python run.py seed"""
import time

from . import agents, library

DAY = 86400


def seed(hub) -> list:
    out = []
    for path in ["product_builder/chrome-extensions/mv3-extension-starter.json",
                 "customer_finder/lead-search-playbooks/retiring-workforce-sweep.json",
                 "marketing/content-seo/seo-pillar-cluster.json"]:
        try:
            t = library.load(path)
            agents.load_goal(t["agent"], t["goal"], t["outline"])
            out.append(f"goal loaded: {t['agent']} ← {t['name']}")
        except FileNotFoundError:
            pass
    # The Office
    for name, contact, value, score in [("Midwest Gas & Electric", "Ana T.", 2400, 91), ("Keystone Aerospace", "Dev P.", 860, 84),
                                        ("Riverbend Chemical", "Jules K.", 640, 88), ("Prairie Grain Co-op", "Lee M.", 300, 41)]:
        hub.closer.add_lead(name, contact, f"{contact.split()[0].lower()}@example.com", "Email", value, score)
    inv = hub.ledger.create_invoice("Granite Water Utility", 2400, "closer")
    hub.ledger.mark_paid(inv["id"])
    hub.ledger.create_invoice("Northline Steel", 1200, "customer_finder", due_days=-5)
    out.append("office: 3 qualified leads (1 below 70 skipped), 2 invoices")
    # The Lobby
    hub.desk.open_ticket("Northline Steel", "Maya R.", "How do I add a second site?", "maya@example.com", mrr=120)
    hub.desk.open_ticket("Keystone Aerospace", "Dev P.", "Teams app not showing on mobile, urgent", "dev@example.com", "Chat", mrr=86)
    hub.desk.open_ticket("Midwest Gas & Electric", "Ana T.", "I want to cancel my plan.", "ana@example.com", mrr=240)
    hub.desk.open_ticket("Atlas Pipeline", "Kim B.", "I was charged twice, please refund $49", "kim@example.com", mrr=49)
    hub.desk.open_ticket("Harbor Rail Services", "Sam R.", "Refund $480 for the annual plan or I will contact my lawyer", "sam@example.com", mrr=40)
    now = time.time()
    hub.retention.upsert_account("acct-1", "Midwest Gas & Electric", "Ana T.", "ana@example.com", "monthly", 240, now - 12 * DAY, 3, 2)
    hub.retention.upsert_account("acct-2", "Copperline Mining", "Rae P.", "rae@example.com", "monthly", 120, now - 1 * DAY, 64, 0)
    hub.retention.upsert_account("acct-3", "Cascade Paper Mills", "Jo H.", "jo@example.com", "monthly", 49, now - 30 * DAY, 0, 1)
    hub.retention.cancelled("acct-3")
    hub.campaigns.create("Knowledge capture — pillar guide", "blog", "How enterprises capture knowledge before senior staff retire",
                         "Full article body here…", scheduled_for=now - 60)
    hub.campaigns.create("Retiring experts thread", "x", "Thread", "5-post thread…", scheduled_for=now + DAY)
    c3 = hub.campaigns.create("Retiring experts search ads", "social", "Ad copy", "Capture what your experts know before they retire.")
    hub.campaigns.request_ads(c3["id"], 600, "HR and operations leaders, US")
    out.append("lobby: 5 tickets, 3 accounts, 3 campaigns (1 due now, ads waiting for approval)")
    return out
