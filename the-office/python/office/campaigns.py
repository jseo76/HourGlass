"""Campaigns (The Lobby) — Marketing's content calendar: draft → scheduled → live.
Publishing counts against Marketing's posts/day and emails/day caps; ad budgets count against spend/week and
spend/month, and new ad budgets above AD_AUTO_APPROVE_USD need the owner password."""
import time
from datetime import datetime

from . import config, events, store
from .adapters import DryRunAds, DryRunPublisher
from .limits import LimitExceeded, LimitGuard
from .security import require

CHANNELS = {"blog": "posts_day", "x": "posts_day", "linkedin": "posts_day", "social": "posts_day", "email": "emails_day"}


def _ts(when) -> float:
    if when is None or when == "":
        return 0.0
    if isinstance(when, (int, float)):
        return float(when)
    return datetime.fromisoformat(str(when)).timestamp()


class Campaigns:
    def __init__(self, publisher=None, ads=None, guard=None):
        self.publisher = publisher or DryRunPublisher()
        self.ads = ads or DryRunAds()
        self.guard = guard or LimitGuard("marketing")

    def _d(self):
        return store.get("campaigns", {"auto_publish": True, "items": [], "log": [], "next": 1})

    def _w(self, d):
        store.put("campaigns", d)

    def _log(self, d, msg):
        d["log"] = (d["log"] + [{"t": time.strftime("%H:%M"), "msg": msg}])[-300:]

    def _get(self, d, cid):
        return next(c for c in d["items"] if c["id"] == cid)

    def set_auto_publish(self, on: bool) -> None:
        d = self._d(); d["auto_publish"] = on; self._w(d)

    def create(self, name, channel, title, body, owner="marketing", audience=0, scheduled_for=None) -> dict:
        channel = channel.lower()
        if channel not in CHANNELS:
            raise ValueError(f"channel must be one of {sorted(CHANNELS)}")
        d = self._d()
        when = _ts(scheduled_for)
        c = {"id": f"C-{d['next']}", "name": name, "channel": channel, "title": title, "body": body, "owner": owner,
             "audience": int(audience), "status": "scheduled" if when else "draft", "scheduled_for": when or None,
             "published_at": None, "publish_id": None, "ad": None, "metrics": {}}
        d["next"] += 1
        d["items"].append(c)
        self._log(d, f"{c['id']} '{name}' created ({c['status']})")
        self._w(d)
        return c

    def schedule(self, cid, when) -> dict:
        d = self._d()
        c = self._get(d, cid)
        c["scheduled_for"], c["status"] = _ts(when), "scheduled"
        self._w(d)
        return c

    def publish(self, cid) -> dict:
        d = self._d()
        c = self._get(d, cid)
        kind = CHANNELS[c["channel"]]
        self.guard.use(kind, max(1, c["audience"]) if kind == "emails_day" else 1)
        c["publish_id"] = self.publisher.publish(c["channel"], c["title"], c["body"], c["audience"])
        c["status"], c["published_at"] = "live", time.time()
        self._log(d, f"{c['id']} '{c['name']}' published on {c['channel']}")
        events.emit("campaign.published", c)
        self._w(d)
        return c

    def publish_due(self) -> list:
        d = self._d()
        if not d["auto_publish"]:
            return []
        now = time.time()
        done = []
        for c in [x for x in d["items"] if x["status"] == "scheduled" and x["scheduled_for"] and x["scheduled_for"] <= now]:
            try:
                done.append(self.publish(c["id"]))
            except LimitExceeded as e:
                d = self._d(); self._log(d, f"publish paused: {e}"); self._w(d)
                break
        return done

    def request_ads(self, cid, budget_usd: float, targeting: str = "") -> dict:
        d = self._d()
        c = self._get(d, cid)
        c["ad"] = {"budget": float(budget_usd), "targeting": targeting, "status": "pending", "requested": time.time(), "ad_id": None}
        self._w(d)
        if budget_usd <= config.AD_AUTO_APPROVE_USD:
            return self._launch(cid)
        d = self._d(); self._log(d, f"{cid} ads {budget_usd:.0f} USD waiting for owner approval"); self._w(d)
        events.emit("ads.pending", {"id": cid, "budget": budget_usd})
        return self._get(self._d(), cid)

    def approve_ads(self, cid, password: str) -> dict:
        require(password)
        return self._launch(cid)

    def reject_ads(self, cid) -> dict:
        d = self._d()
        c = self._get(d, cid)
        if c["ad"]:
            c["ad"]["status"] = "rejected"
        self._w(d)
        return c

    def _launch(self, cid) -> dict:
        d = self._d()
        c = self._get(d, cid)
        self.guard.charge_usd(c["ad"]["budget"])      # raises LimitExceeded if over weekly/monthly ad spend
        c["ad"]["ad_id"] = self.ads.launch(c["name"], c["ad"]["budget"], c["ad"]["targeting"])
        c["ad"]["status"] = "live"
        self._log(d, f"{cid} ads live · budget {c['ad']['budget']:.0f} USD")
        events.emit("ads.live", c)
        self._w(d)
        return c

    def record_metrics(self, cid, **metrics) -> dict:
        d = self._d()
        c = self._get(d, cid)
        c["metrics"].update(metrics)
        self._w(d)
        return c

    def pending_approvals(self) -> list:
        return [c for c in self._d()["items"] if c["ad"] and c["ad"]["status"] == "pending"]

    def snapshot(self) -> dict:
        d = self._d()
        items = d["items"]
        return {"auto_publish": d["auto_publish"], "live": len([c for c in items if c["status"] == "live"]),
                "scheduled": len([c for c in items if c["status"] == "scheduled"]),
                "pending_ads": [{"id": c["id"], "name": c["name"], "budget": c["ad"]["budget"]} for c in self.pending_approvals()],
                "items": items[-60:], "log": d["log"][-40:], "limits": self.guard.snapshot()}
