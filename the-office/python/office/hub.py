"""One object that wires every room, every adapter and every plugin together.
Server, CLI and agents all use the same Hub."""
from . import events, store
from .adapters import (DryRunAds, DryRunNotifier, DryRunOutbound, DryRunPayments, DryRunPublisher, DryRunWallet,
                       StubSearch)
from .campaigns import Campaigns
from .closer import Closer
from .ledger import Ledger
from .limits import LimitGuard
from .plugins import manager
from .retention import Retention
from .support import SupportDesk
from .watchdog import Watchdog


class Hub:
    def __init__(self):
        manager.load(self)
        A = manager.get_adapter                      # ADAPTER_<KIND>=<plugin id> in .env picks a plugin adapter
        self.outbound = A("outbound", DryRunOutbound())
        self.search = A("search", StubSearch())
        # The Office
        self.ledger = Ledger(wallet=A("wallet", DryRunWallet()))
        self.closer = Closer(self.ledger, outbound=self.outbound)
        # The Lobby
        self.retention = Retention(outbound=self.outbound)
        self.desk = SupportDesk(outbound=self.outbound, payments=A("payments", DryRunPayments()), retention=self.retention)
        self.campaigns = Campaigns(publisher=A("publisher", DryRunPublisher()), ads=A("ads", DryRunAds()))
        self.watchdog = Watchdog(self, notifier=A("notifier", DryRunNotifier()))
        # Per-room provider override (set via UI/API, falls back to .env OFFICE_PROVIDER)
        self.room_providers = {}

    def working(self) -> dict:
        ws = store.get("workspaces", {})

        def active(k):
            w = ws.get(k)
            return bool(w) and any(v == "active" for v in w["leaf_status"].values())
        return {"customer_finder": active("customer_finder") and not LimitGuard("customer_finder").blocked(),
                "product_builder": active("product_builder")}

    def tick(self) -> list:
        """One round of overnight work across both rooms. Returns event strings."""
        ev = []
        try:
            if self.closer.should_take_over(self.working()):
                deal = self.closer.step()
                if deal:
                    ev.append(f"closer: {deal['name']} → {deal['stage']}")
            r = self.ledger.request_sweep()
            if r["status"] != "nothing_to_sweep":
                ev.append(f"ledger: sweep {r['status']} {r.get('amount', '')}")
            for _ in range(20):
                t = self.desk.step()
                if not t:
                    break
                ev.append(f"support: {t['id']} {t['customer']} → {t['stage']}")
            for c in self.campaigns.publish_due():
                ev.append(f"marketing: published {c['id']} {c['name']}")
            for _ in range(10):
                a = self.retention.step()
                if not a:
                    break
                ev.append(f"retention: {a['name']} · {a['template']} ({a['status']})")
            ev += [f"watchdog: {x}" for x in self.watchdog.check()]
            if self.watchdog.maybe_briefing():
                ev.append("watchdog: morning briefing sent")
        finally:
            n = events.flush()
            if n:
                ev.append(f"events: {n} delivered to plugins")
        return ev

    def snapshot(self) -> dict:
        return {"ledger": self.ledger.snapshot(), "closer": self.closer.snapshot(), "support": self.desk.snapshot(),
                "campaigns": self.campaigns.snapshot(), "retention": self.retention.snapshot(), "watchdog": self.watchdog.snapshot(),
                "workspaces": store.get("workspaces", {}), "working": self.working(), "outbox": store.get("outbox", [])[-60:],
                "room_providers": self.room_providers}
