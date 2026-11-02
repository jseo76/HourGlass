"""Support desk (The Lobby) — answers tickets 24/7 with the support macros.
new → triaged → replied → (waiting) → resolved
Refunds up to REFUND_AUTO_USD are paid automatically; bigger refunds and anything legal wait for the owner.
Cancellation requests are handed to Retention for a save attempt."""
import re
import time

from . import config, events, library, store
from .adapters import DryRunOutbound, DryRunPayments
from .security import require

STAGES = ["new", "triaged", "replied", "waiting", "resolved"]
RESOLVE_AFTER_HOURS = 48

TAG_RULES = [  # first match wins
    ("legal", r"\b(lawyer|attorney|sue|lawsuit|legal action|chargeback)\b"),
    ("refund", r"\b(refund|money back|charged twice|double charged|overcharged)\b"),
    ("cancel", r"\b(cancel|unsubscribe|close my account|stop my plan)\b"),
    ("billing", r"\b(invoice|billing|payment|receipt|card declined)\b"),
    ("bug", r"(bug|broken|error|not working|crash|doesn.?t work|not showing|won.?t load)"),
    ("howto", r"(how do i|how to|where is|can i|is there a way)"),
]

DEFAULT_INSTRUCTIONS = """Voice: friendly, plain words, no jargon. Sign off as "The team".
Reply within 15 minutes, any hour.
Refunds: up to the auto limit automatically, above that ask the owner.
Bugs: acknowledge, reproduce, send to Product Builder.
Cancellations: always offer pause first, then 20% annual.
Never share other customers' data. Escalate legal threats to the owner."""


class SupportDesk:
    def __init__(self, outbound=None, payments=None, retention=None, draft=None):
        """draft: optional callable(instructions, macro_text, ticket) -> text (e.g. an LLM rewrite)."""
        self.outbound = outbound or DryRunOutbound()
        self.payments = payments or DryRunPayments()
        self.retention = retention
        self.draft = draft

    def _d(self):
        return store.get("support", {"auto": True, "instructions": DEFAULT_INSTRUCTIONS, "tickets": [], "log": [], "next": 2290})

    def _w(self, d):
        store.put("support", d)

    def _log(self, d, msg):
        d["log"] = (d["log"] + [{"t": time.strftime("%H:%M"), "msg": msg}])[-300:]

    def _get(self, d, tid):
        return next(t for t in d["tickets"] if t["id"] == tid)

    @property
    def instructions(self) -> str:
        return self._d()["instructions"]

    def set_instructions(self, text: str) -> None:
        d = self._d(); d["instructions"] = text; self._w(d)

    def set_auto(self, on: bool) -> None:
        d = self._d(); d["auto"] = on; self._w(d)

    def open_ticket(self, customer, contact, text, email="", channel="Email", subject="", mrr=0.0) -> dict:
        d = self._d()
        now = time.time()
        t = {"id": f"T-{d['next']}", "customer": customer, "contact": contact, "email": email, "channel": channel,
             "subject": subject, "mrr": mrr, "stage": "new", "tag": None, "urgency": "normal", "refund_amount": None,
             "opened": now, "updated": now, "first_reply": None, "escalated": None, "rating": None,
             "history": [{"t": now, "in": text}]}
        d["next"] += 1
        d["tickets"].append(t)
        self._log(d, f"{t['id']} opened by {customer}")
        self._w(d)
        events.emit("ticket.opened", t)
        return t

    @staticmethod
    def triage(text: str, mrr: float = 0):
        """Returns (tag, urgency, refund_amount)."""
        low = text.lower()
        tag = "other"
        for name, rx in TAG_RULES:
            if re.search(rx, low):
                tag = name
                break
        urgency = "high" if (mrr >= 200 or re.search(r"\b(urgent|asap|down|outage)\b", low)) else "normal"
        m = re.search(r"\$\s?(\d+(?:\.\d{1,2})?)", text)
        return tag, urgency, (float(m.group(1)) if m else None)

    def _macro(self, when=None, tag=None):
        for t in library.find("support"):
            if when and t.get("when") != when:
                continue
            if tag and tag not in t.get("tags", []):
                continue
            return t
        return None

    def _send(self, d, t, body, subject="", label="reply"):
        if self.draft:
            body = self.draft(d["instructions"], body, t)
        self.outbound.send(t["channel"], t["email"] or t["contact"], subject or ("Re: " + (t["subject"] or t["id"])), body)
        now = time.time()
        t["history"].append({"t": now, "out": body, "macro": label})
        t["updated"] = now
        t["first_reply"] = t["first_reply"] or now
        self._log(d, f"{t['id']} {t['customer']}: sent '{label}'")

    def _reply(self, d, t, macro, extra=None) -> bool:
        if not macro:
            self._log(d, f"{t['id']}: no macro found")
            return False
        vals = {"first_name": t["contact"].split(" ")[0], "business": t["customer"], "ticket": t["id"],
                "help_link": "https://example.com/help", "review_link": "https://example.com/review", **(extra or {})}
        self._send(d, t, library.fill(macro["body"], vals), library.fill(macro.get("subject", ""), vals), macro["name"])
        return True

    def _escalate(self, d, t, reason):
        t["stage"] = "waiting"
        t["escalated"] = {"reason": reason, "at": time.time()}
        self._log(d, f"{t['id']} escalated to owner: {reason}")

    def step(self):
        """Handle one ticket. The night loop calls this until it returns None."""
        d = self._d()
        if not d["auto"]:
            return None
        now = time.time()
        queue = sorted([t for t in d["tickets"] if t["stage"] != "resolved" and not t["escalated"]],
                       key=lambda t: (t["urgency"] != "high", t["opened"]))
        for t in queue:
            if t["stage"] == "new":
                tag, urg, amt = self.triage(t["history"][-1]["in"], t["mrr"])
                t.update(tag=tag, urgency=urg, refund_amount=amt)
                self._reply(d, t, self._macro(when="Acknowledge"))
                t["stage"] = "triaged"
            elif t["stage"] == "triaged":
                tag = t["tag"]
                if tag == "legal":
                    self._escalate(d, t, "legal question")
                elif tag == "refund":
                    amt = t["refund_amount"]
                    if amt is not None and amt <= config.REFUND_AUTO_USD:
                        self.payments.refund(t["customer"], amt, t["id"])
                        self._reply(d, t, self._macro(tag="refund"), {"amount": "$%.2f" % amt})
                        t["stage"] = "replied"
                    else:
                        self._escalate(d, t, "refund %s over auto limit" % ("$%.2f" % amt if amt else "(amount unknown)"))
                elif tag == "cancel":
                    if self.retention:
                        self.retention.save_attempt(t["email"], t["customer"], "asked support to cancel")
                    self._reply(d, t, self._macro(tag="cancel"))
                    t["stage"] = "replied"
                else:
                    m = self._macro(tag=tag) or self._macro(tag="other")
                    if m:
                        self._reply(d, t, m)
                        t["stage"] = "replied"
                    else:
                        self._escalate(d, t, f"no macro for '{tag}'")
            elif t["stage"] == "replied" and now - t["updated"] > RESOLVE_AFTER_HOURS * 3600:
                self._reply(d, t, self._macro(when="Resolve"))
                t["stage"] = "resolved"
            else:
                continue
            self._w(d)
            events.emit("ticket.escalated" if t["escalated"] else ("ticket.resolved" if t["stage"] == "resolved" else "ticket.updated"), t)
            return t
        self._w(d)
        return None

    def customer_reply(self, tid: str, text: str) -> dict:
        d = self._d()
        t = self._get(d, tid)
        t["history"].append({"t": time.time(), "in": text})
        tag, urg, amt = self.triage(text, t["mrr"])
        if tag == "other" and any(w in text.lower() for w in ("thanks", "thank you", "worked", "fixed", "all good")):
            t["stage"] = "resolved"
        else:
            t.update(stage="triaged", tag=tag, urgency=urg, refund_amount=amt or t["refund_amount"])
        t["updated"] = time.time()
        self._w(d)
        return t

    def agent_reply(self, tid: str, text: str) -> dict:
        """A free-form reply (from the Support agent or the owner)."""
        d = self._d()
        t = self._get(d, tid)
        self._send(d, t, text, label="custom")
        t["stage"], t["escalated"] = "replied", None
        self._w(d)
        return t

    def approve_refund(self, tid: str, password: str, amount: float | None = None) -> dict:
        require(password)
        d = self._d()
        t = self._get(d, tid)
        amt = amount if amount is not None else (t["refund_amount"] or 0)
        self.payments.refund(t["customer"], amt, t["id"])
        self._reply(d, t, self._macro(tag="refund"), {"amount": "$%.2f" % amt})
        t["stage"], t["escalated"] = "replied", None
        self._w(d)
        return t

    def resolve(self, tid: str, rating: int | None = None) -> dict:
        d = self._d()
        t = self._get(d, tid)
        t["stage"], t["rating"], t["escalated"] = "resolved", rating, None
        self._log(d, f"{t['id']} resolved" + (f" · {rating}★" if rating else ""))
        self._w(d)
        events.emit("ticket.resolved", t)
        return t

    def sla_breaches(self) -> list:
        lim = config.SUPPORT_SLA_MIN * 60
        now = time.time()
        return [t for t in self._d()["tickets"] if t["first_reply"] is None and t["stage"] != "resolved" and now - t["opened"] > lim]

    def escalations(self) -> list:
        return [t for t in self._d()["tickets"] if t["escalated"]]

    def snapshot(self) -> dict:
        d = self._d()
        tk = d["tickets"]
        return {"auto": d["auto"], "instructions": d["instructions"],
                "open": len([t for t in tk if t["stage"] != "resolved"]),
                "mrr_on_open": round(sum(t["mrr"] for t in tk if t["stage"] != "resolved"), 2),
                "escalations": [{"id": t["id"], "customer": t["customer"], **t["escalated"]} for t in tk if t["escalated"]],
                "tickets": tk[-60:], "log": d["log"][-40:]}
