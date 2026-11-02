"""Retention (The Lobby) — scores churn risk, sends check-ins, save offers, win-backs and annual upsells.
Uses templates in data/templates/retention/. Discounts above DISCOUNT_MAX_AUTO_PCT wait for the owner password."""
import time
import uuid

from . import config, events, library, store
from .adapters import DryRunOutbound
from .security import require

DAY = 86400
WINBACK_DAYS = [(1, "Win-back 1"), (7, "Win-back 2"), (21, "Win-back 3")]


class Retention:
    def __init__(self, outbound=None):
        self.outbound = outbound or DryRunOutbound()

    def _d(self):
        return store.get("retention", {"auto": True, "accounts": {}, "actions": [], "log": []})

    def _w(self, d):
        store.put("retention", d)

    def _log(self, d, msg):
        d["log"] = (d["log"] + [{"t": time.strftime("%H:%M"), "msg": msg}])[-300:]

    def set_auto(self, on: bool) -> None:
        d = self._d(); d["auto"] = on; self._w(d)

    def upsert_account(self, account_id, name, contact, email, plan="monthly", mrr=0.0, last_active=None,
                       usage_30d=0, tickets_30d=0, status="active") -> dict:
        d = self._d()
        a = d["accounts"].get(account_id, {"sent": [], "cancelled_at": None})
        a.update(id=account_id, name=name, contact=contact, email=email, plan=plan, mrr=float(mrr),
                 last_active=last_active or time.time(), usage_30d=int(usage_30d), tickets_30d=int(tickets_30d), status=status)
        d["accounts"][account_id] = a
        self._w(d)
        return a

    @staticmethod
    def score(a: dict, now: float | None = None) -> int:
        """Churn risk 0-100. Tune the weights to your product."""
        now = now or time.time()
        idle_days = max(0.0, (now - a["last_active"]) / DAY)
        risk = min(40, idle_days * 3)
        risk += 25 if a["usage_30d"] < 5 else (10 if a["usage_30d"] < 15 else 0)
        risk += min(20, a["tickets_30d"] * 5)
        risk += 10 if a["plan"] == "monthly" else 0
        risk += 5 if a["mrr"] < 50 else 0
        return int(min(100, round(risk)))

    def at_risk(self, threshold: int = 60) -> list:
        out = []
        for a in self._d()["accounts"].values():
            if a["status"] == "active":
                s = self.score(a)
                if s >= threshold:
                    out.append({**a, "risk": s})
        return sorted(out, key=lambda x: -x["risk"])

    def cancelled(self, account_id) -> dict:
        d = self._d()
        a = d["accounts"][account_id]
        a["status"], a["cancelled_at"] = "cancelled", time.time()
        self._log(d, f"{a['name']} cancelled — win-back sequence started")
        self._w(d)
        return a

    def _template(self, when):
        found = library.find("retention", when=when)
        return found[0] if found else None

    def _recent(self, a, when, days):
        return any(s["when"] == when and time.time() - s["t"] < days * DAY for s in a["sent"])

    def _send(self, d, a, when, discount_pct=None):
        t = self._template(when)
        if not t:
            self._log(d, f"no retention template for '{when}'")
            return None
        pct = t.get("discount_pct", 0) if discount_pct is None else discount_pct
        action = {"id": uuid.uuid4().hex[:8], "account": a["id"], "name": a["name"], "when": when, "template": t["name"],
                  "discount_pct": pct, "t": time.time(), "status": "sent"}
        if pct and pct > config.DISCOUNT_MAX_AUTO_PCT:
            action["status"] = "pending"
            self._log(d, f"{a['name']}: '{t['name']}' with {pct}% off waits for owner approval")
        else:
            self._deliver(a, t, pct)
            self._log(d, f"{a['name']}: sent '{t['name']}'")
        a["sent"].append({"when": when, "t": time.time()})
        d["actions"].append(action)
        events.emit("retention.action", action)
        return action

    def _deliver(self, a, t, pct):
        vals = {"first_name": a["contact"].split(" ")[0], "business": a["name"], "discount": f"{pct}%",
                "plan": a["plan"], "mrr": "%.2f" % a["mrr"], "link": "https://example.com/account"}
        self.outbound.send(t.get("channel", "Email"), a["email"], library.fill(t.get("subject", ""), vals), library.fill(t["body"], vals))

    def step(self):
        """One retention action (check-in, upsell or win-back). Call on a schedule."""
        d = self._d()
        if not d["auto"]:
            return None
        now = time.time()
        for a in d["accounts"].values():
            if any(now - s["t"] < 3 * DAY for s in a["sent"]):
                continue
            act = None
            if a["status"] == "cancelled" and a["cancelled_at"]:
                days = (now - a["cancelled_at"]) / DAY
                for need, when in WINBACK_DAYS:
                    if days >= need and not any(s["when"] == when for s in a["sent"]):
                        act = self._send(d, a, when)
                        break
            elif a["status"] == "active":
                risk = self.score(a, now)
                if risk >= 60 and not self._recent(a, "Check-in", 14):
                    act = self._send(d, a, "Check-in")
                elif risk < 30 and a["plan"] == "monthly" and a["usage_30d"] >= 30 and not self._recent(a, "Upsell", 30):
                    act = self._send(d, a, "Upsell")
            if act:
                self._w(d)
                return act
        self._w(d)
        return None

    def save_attempt(self, email: str, name: str, reason: str = ""):
        """Called by Support when a customer asks to cancel."""
        d = self._d()
        a = next((x for x in d["accounts"].values() if x["email"] == email), None)
        if not a:
            a = {"id": "acct-" + uuid.uuid4().hex[:6], "name": name, "contact": name, "email": email, "plan": "monthly",
                 "mrr": 0.0, "last_active": time.time(), "usage_30d": 0, "tickets_30d": 1, "status": "active", "sent": [], "cancelled_at": None}
            d["accounts"][a["id"]] = a
        self._log(d, f"save attempt for {name}: {reason}")
        act = self._send(d, a, "Save offer")
        self._w(d)
        return act

    def approve_action(self, action_id: str, password: str) -> dict:
        require(password)
        d = self._d()
        act = next(x for x in d["actions"] if x["id"] == action_id)
        a = d["accounts"][act["account"]]
        self._deliver(a, self._template(act["when"]), act["discount_pct"])
        act["status"] = "sent"
        self._log(d, f"{a['name']}: approved '{act['template']}' ({act['discount_pct']}% off)")
        self._w(d)
        return act

    def pending(self) -> list:
        return [x for x in self._d()["actions"] if x["status"] == "pending"]

    def snapshot(self) -> dict:
        d = self._d()
        return {"auto": d["auto"], "accounts": len(d["accounts"]), "at_risk": self.at_risk()[:20],
                "pending": self.pending(), "actions": d["actions"][-40:], "log": d["log"][-40:]}
