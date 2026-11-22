"""Demo data so a dry-run night has something to do: python run.py seed

Trimmed to the two things that survived the cleanup: the Coder's goal and an invoice that
Ledger can show against a Coinbase checkout. The closer leads, support tickets, retention
accounts and campaigns were seeded for agents that no longer exist.
"""
from . import agents, library


def seed(hub) -> list:
    out = []
    for path in ["product_builder/chrome-extensions/mv3-extension-starter.json"]:
        try:
            t = library.load(path)
            agents.load_goal(t["agent"], t["goal"], t["outline"])
            out.append(f"goal loaded: {t['agent']} <- {t['name']}")
        except FileNotFoundError:
            pass
    inv = hub.ledger.create_invoice("Granite Water Utility", 2400, "owner")
    hub.ledger.mark_paid(inv["id"])
    hub.ledger.create_invoice("Northline Steel", 1200, "owner", due_days=-5)
    out.append("office: 1 paid invoice + 1 overdue invoice (Ledger / Coinbase)")
    return out
