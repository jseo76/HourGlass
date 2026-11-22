"""One object that wires the surviving pieces together. Server, CLI and agents all use the same Hub.

Trimmed to what can actually earn: the Ledger (which creates the invoice a Coinbase checkout
charges against) and the Coder's supporting machinery. The Closer, SupportDesk, Retention,
Campaigns and Watchdog were removed -- every one of them reached the outside world only through a
DryRun/stub adapter, so they could not produce a dollar and their tick() work was never invoked.
"""
from . import store
from .adapters import DryRunWallet, StubSearch
from .ledger import Ledger
from .limits import LimitGuard
from .plugins import manager


class Hub:
    def __init__(self):
        manager.load(self)
        A = manager.get_adapter                      # ADAPTER_<KIND>=<plugin id> in .env picks a plugin adapter
        self.search = A("search", StubSearch())
        # The Office: Ledger creates the invoice; coinbase_business makes the checkout that pays it.
        self.ledger = Ledger(wallet=A("wallet", DryRunWallet()))
        # Per-room provider override (set via UI/API, falls back to .env OFFICE_PROVIDER)
        self.room_providers = {}

    def working(self) -> dict:
        ws = store.get("workspaces", {})

        def active(k):
            w = ws.get(k)
            return bool(w) and any(v == "active" for v in w["leaf_status"].values())
        return {"product_builder": active("product_builder")}

    def snapshot(self) -> dict:
        return {"ledger": self.ledger.snapshot(),
                "workspaces": store.get("workspaces", {}), "working": self.working(),
                "outbox": store.get("outbox", [])[-60:], "room_providers": self.room_providers}
