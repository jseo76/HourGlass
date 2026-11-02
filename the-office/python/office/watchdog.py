"""Watchdog (The Lobby, always on) — watches every agent and the money, and only wakes the owner when needed.
Also writes the morning briefing."""
import time

from . import config, events, store
from .adapters import DryRunNotifier
from .limits import LimitGuard

REPEAT_HOURS = 6


class Watchdog:
    def __init__(self, hub, notifier=None):
        self.hub = hub
        self.notifier = notifier or DryRunNotifier()

    def _d(self):
        return store.get("watchdog", {"seen": {}, "alerts": [], "last_briefing": None})

    def _w(self, d):
        store.put("watchdog", d)

    def findings(self) -> list:
        """[(key, level, text)] — level 'alert' needs you, 'warn' is FYI."""
        h = self.hub
        out = []
        for agent in ("customer_finder", "marketing"):
            snap = LimitGuard(agent).snapshot()
            if snap["blocked"]:
                out.append((f"limit:{agent}", "alert", f"{agent} hit a usage cap and is paused."))
            for k, m in snap["meters"].items():
                if m["cap"] and 0.8 <= m["used"] / m["cap"] < 1:
                    out.append((f"limit80:{agent}:{k}", "warn", f"{agent} {k} at {round(100 * m['used'] / m['cap'])}%."))
        od = h.ledger.overdue()
        if od:
            out.append(("overdue", "warn", f"{len(od)} overdue invoice(s): {', '.join(i['id'] for i in od[:5])}."))
        ps = h.ledger.snapshot()["pending_sweep"]
        if ps:
            out.append(("sweep", "alert", f"Sweep of {ps['amount']:.2f} USD waits for your approval."))
        for c in h.campaigns.pending_approvals():
            out.append((f"ads:{c['id']}", "alert", f"Ad budget {c['ad']['budget']:.0f} USD for '{c['name']}' waits for approval."))
        for t in h.desk.escalations():
            out.append((f"esc:{t['id']}", "alert", f"Ticket {t['id']} ({t['customer']}) escalated: {t['escalated']['reason']}."))
        br = h.desk.sla_breaches()
        if br:
            out.append(("sla", "warn", f"{len(br)} ticket(s) past the {config.SUPPORT_SLA_MIN}-min first-reply target."))
        for a in h.retention.pending():
            out.append((f"disc:{a['id']}", "alert", f"{a['name']}: {a['discount_pct']}% discount waits for approval."))
        stuck = [x for x in h.closer.snapshot()["deals"] if x["stage"] == "negotiating"]
        if len(stuck) >= 3:
            out.append(("closer:stuck", "warn", f"{len(stuck)} deals sitting in negotiation."))
        return out

    def check(self) -> list:
        d = self._d()
        now = time.time()
        sent = []
        for key, level, text in self.findings():
            if now - d["seen"].get(key, 0) < REPEAT_HOURS * 3600:
                continue
            d["seen"][key] = now
            d["alerts"] = (d["alerts"] + [{"t": time.strftime("%Y-%m-%d %H:%M"), "level": level, "text": text}])[-300:]
            if level == "alert":
                self.notifier.notify(text)
            sent.append(text)
            events.emit("alert", {"level": level, "text": text})
        self._w(d)
        return sent

    def briefing(self) -> str:
        h = self.hub
        led, cl, sup = h.ledger.snapshot(), h.closer.snapshot(), h.desk.snapshot()
        cam, ret = h.campaigns.snapshot(), h.retention.snapshot()
        paid = [i for i in led["invoices"] if i["status"] == "paid"]
        lines = [
            "Morning briefing — " + time.strftime("%a %d %b"),
            f"Money: {len(paid)} paid invoices, {led['outstanding']:.2f} USD outstanding, {led['unswept']:.2f} USD not yet swept.",
            f"Sales: {len([x for x in cl['deals'] if x['stage'] == 'won'])} won, "
            f"{len([x for x in cl['deals'] if x['stage'] not in ('won', 'lost')])} open deals.",
            f"Support: {sup['open']} open tickets, {len(sup['escalations'])} need you.",
            f"Marketing: {cam['live']} live, {cam['scheduled']} scheduled, {len(cam['pending_ads'])} ad budgets waiting.",
            f"Retention: {len(ret['at_risk'])} accounts at risk, {len(ret['pending'])} discounts waiting.",
        ]
        needs = [t for _, lvl, t in self.findings() if lvl == "alert"]
        lines.append("Needs you: " + (" | ".join(needs) if needs else "nothing."))
        return "\n".join(lines)

    def maybe_briefing(self):
        d = self._d()
        today = time.strftime("%Y-%m-%d")
        if time.localtime().tm_hour >= config.BRIEFING_HOUR and d.get("last_briefing") != today:
            text = self.briefing()
            d["last_briefing"] = today
            self._w(d)
            self.notifier.notify(text)
            return text
        return None

    def snapshot(self) -> dict:
        return {"alerts": self._d()["alerts"][-40:], "findings": [{"level": l, "text": t} for _, l, t in self.findings()]}
