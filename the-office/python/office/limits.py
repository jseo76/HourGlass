"""Per-agent usage caps (searches/day, queries/day, spend/week, spend/month).
Caps can only be changed or bypassed with the owner password."""
from datetime import datetime, timedelta, timezone

from . import events, store
from .security import require

PERIOD_FMT = {"day": "%Y-%m-%d", "week": "%G-W%V", "month": "%Y-%m"}

DEFAULTS = {
    "customer_finder": {"searches_day": (500, "day"), "queries_day": (2000, "day"),
                        "spend_week": (50.0, "week"), "spend_month": (200.0, "month")},
    "marketing": {"posts_day": (24, "day"), "emails_day": (5000, "day"),
                  "spend_week": (400.0, "week"), "spend_month": (1500.0, "month")},
}


class LimitExceeded(RuntimeError):
    pass


def _now():
    return datetime.now(timezone.utc)


class LimitGuard:
    def __init__(self, agent: str):
        self.agent = agent
        data = store.get("limits", {})
        if agent not in data:
            data[agent] = {"caps": {k: {"cap": c, "period": p} for k, (c, p) in DEFAULTS.get(agent, {}).items()},
                           "usage": {}, "bypass_until": None}
            store.put("limits", data)

    def _d(self):
        return store.get("limits", {})[self.agent]

    def _w(self, d):
        data = store.get("limits", {})
        data[self.agent] = d
        store.put("limits", data)

    def _bucket(self, kind, d):
        return f"{kind}@{_now().strftime(PERIOD_FMT[d['caps'][kind]['period']])}"

    def bypassed(self) -> bool:
        b = self._d().get("bypass_until")
        return bool(b) and datetime.fromisoformat(b) > _now()

    def check(self, kind: str, amount: float = 1) -> None:
        d = self._d()
        if kind not in d["caps"] or self.bypassed():
            return
        cap = d["caps"][kind]["cap"]
        used = d["usage"].get(self._bucket(kind, d), 0)
        if used + amount > cap:
            events.emit("limit.hit", {"agent": self.agent, "kind": kind, "cap": cap, "used": used})
            raise LimitExceeded(f"{self.agent}: {kind} cap {cap} reached (used {round(used, 2)}).")

    def record(self, kind: str, amount: float = 1) -> None:
        d = self._d()
        if kind not in d["caps"]:
            return
        b = self._bucket(kind, d)
        d["usage"][b] = d["usage"].get(b, 0) + amount
        self._w(d)

    def use(self, kind: str, amount: float = 1) -> None:
        self.check(kind, amount)
        self.record(kind, amount)

    def charge_usd(self, amount: float) -> None:
        for k in ("spend_week", "spend_month"):
            self.check(k, amount)
        for k in ("spend_week", "spend_month"):
            self.record(k, amount)

    def blocked(self) -> bool:
        if self.bypassed():
            return False
        d = self._d()
        return any(d["usage"].get(self._bucket(k, d), 0) >= v["cap"] for k, v in d["caps"].items())

    def set_cap(self, kind: str, cap: float, password: str) -> None:
        require(password)
        d = self._d()
        d["caps"][kind]["cap"] = cap
        self._w(d)

    def bypass(self, hours: float, password: str) -> None:
        require(password)
        d = self._d()
        d["bypass_until"] = (_now() + timedelta(hours=hours)).isoformat()
        self._w(d)

    def end_bypass(self) -> None:
        d = self._d()
        d["bypass_until"] = None
        self._w(d)

    def snapshot(self) -> dict:
        d = self._d()
        return {"bypass_until": d.get("bypass_until"), "blocked": self.blocked(),
                "meters": {k: {"used": round(d["usage"].get(self._bucket(k, d), 0), 2), "cap": v["cap"], "period": v["period"]}
                           for k, v in d["caps"].items()}}
