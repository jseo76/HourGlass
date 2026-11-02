"""Closer — contacts leads and closes sales, using the owner's instructions and the closer templates.
Takes over automatically when Customer Finder or Product Builder are not working."""
import time
import uuid

from . import events, library, store
from .adapters import DryRunOutbound

STAGES = ["new", "contacted", "replied", "negotiating", "won", "lost"]
MAX_FOLLOWUPS = 2
FOLLOWUP_DELAY_HOURS = 72   # wait between touches so step() running on a schedule doesn't send them back-to-back

DEFAULT_INSTRUCTIONS = """Tone: warm, short, no hype. Never promise results.
Price floor: $500/mo per site. Max discount 20% for annual.
Only contact businesses Customer Finder scored 70+.
No messages before 9am or after 7pm in the lead's timezone.
Stop after the Breakup message. Escalate any legal or refund question to the owner."""


class Closer:
    def __init__(self, ledger, outbound=None, personalize=None):
        """personalize: optional callable(instructions, template_text, deal) -> text (e.g. an LLM rewrite)."""
        self.ledger = ledger
        self.outbound = outbound or DryRunOutbound()
        self.personalize = personalize

    def _d(self):
        return store.get("closer", {"auto": True, "instructions": DEFAULT_INSTRUCTIONS, "deals": [], "log": []})

    def _w(self, d):
        store.put("closer", d)

    def _log(self, d, msg):
        d["log"] = (d["log"] + [{"t": time.strftime("%H:%M"), "msg": msg}])[-200:]

    @property
    def instructions(self) -> str:
        return self._d()["instructions"]

    def set_instructions(self, text: str) -> None:
        d = self._d()
        d["instructions"] = text
        self._w(d)

    def set_auto(self, on: bool) -> None:
        d = self._d()
        d["auto"] = on
        self._w(d)

    def should_take_over(self, working: dict) -> bool:
        """working: {"customer_finder": bool, "product_builder": bool}"""
        return self._d()["auto"] and not all(working.values())

    def add_lead(self, name, contact, email="", channel="Email", value=0.0, score=0, **extra) -> dict | None:
        """extra: track (picks templates with the same "track"), vars (template values), needs_mockup, website, issues…"""
        if score < 70:
            return None
        d = self._d()
        if any(x["name"] == name and x["stage"] not in ("won", "lost") for x in d["deals"]):
            return None
        deal = {"id": uuid.uuid4().hex[:8], "name": name, "contact": contact, "email": email, "channel": channel,
                "value": value, "score": score, "stage": "new", "followups": 0, "history": [], **extra}
        d["deals"].append(deal)
        self._log(d, f"New lead {name} (score {score})")
        self._w(d)
        events.emit("lead.added", deal)
        return deal

    def _template(self, when: str, track: str | None = None):
        found = (library.find("closer", when=when, track=track) if track else []) or library.find("closer", when=when, track=None)
        return found[0] if found else None

    def update_lead(self, deal_id: str, **fields) -> dict:
        d = self._d()
        deal = next(x for x in d["deals"] if x["id"] == deal_id or x["name"] == deal_id)
        if "vars" in fields:
            fields["vars"] = {**deal.get("vars", {}), **fields["vars"]}
        deal.update(fields)
        self._log(d, f"{deal['name']} updated ({', '.join(fields)})")
        self._w(d)
        return deal

    def _send(self, d, deal, when):
        if deal.get("needs_mockup") and not deal.get("mockup_url"):
            return False   # waits until a mockup/preview link is attached
        t = self._template(when, deal.get("track"))
        if not t:
            self._log(d, f"No '{when}' template — skipped {deal['name']}")
            return False
        contact = (deal.get("contact") or "").strip()
        first = contact.split(" ")[0] if contact and contact.lower() != deal["name"].lower() else "there"
        vals = {"first_name": first, "business": deal["name"], "price": f"${round(deal['value'] / 2)}",
                "offer": "2-location pilot", "booking_link": "https://example.com/book",
                "website": deal.get("website", ""), "mockup_link": deal.get("mockup_url", ""), **deal.get("vars", {})}
        subject, body = library.fill(t.get("subject", ""), vals), library.fill(t["body"], vals)
        if self.personalize:
            body = self.personalize(d["instructions"], body, deal)
        self.outbound.send(t.get("channel", deal["channel"]), deal["email"] or deal["contact"], subject, body)
        deal["history"].append({"t": time.strftime("%Y-%m-%d %H:%M"), "out": body, "template": t["name"]})
        deal["last_sent"] = time.time()
        self._log(d, f"{deal['name']}: sent '{t['name']}'")
        return True

    def step(self) -> dict | None:
        """Do one unit of work on the next deal that needs action. Call this on a schedule."""
        d = self._d()
        for deal in d["deals"]:
            st = deal["stage"]
            due = time.time() - deal.get("last_sent", 0) >= FOLLOWUP_DELAY_HOURS * 3600
            if st == "new" and self._send(d, deal, "First touch"):
                deal["stage"] = "contacted"
            elif st == "contacted" and due:
                if deal["followups"] < MAX_FOLLOWUPS and self._send(d, deal, "Follow-up"):
                    deal["followups"] += 1
                elif deal["followups"] >= MAX_FOLLOWUPS and self._send(d, deal, "Breakup"):
                    deal["stage"] = "lost"
                else:
                    continue
            elif st == "replied" and self._send(d, deal, "Offer / close"):
                deal["stage"] = "negotiating"
            else:
                continue
            self._w(d)
            events.emit("deal.updated", deal)
            return deal
        self._w(d)
        return None

    def record_reply(self, deal_id: str, text: str, signed: bool = False) -> dict:
        d = self._d()
        deal = next(x for x in d["deals"] if x["id"] == deal_id)
        deal["history"].append({"t": time.strftime("%Y-%m-%d %H:%M"), "in": text})
        if signed:
            deal["stage"] = "won"
            inv = self.ledger.create_invoice(deal["name"], deal["value"], "closer", email=deal["email"])
            self._log(d, f"{deal['name']} signed → {inv['id']} sent by Ledger")
        elif deal["stage"] in ("contacted", "new"):
            deal["stage"] = "replied"
        self._w(d)
        events.emit("deal.won" if signed else "deal.replied", deal)
        return deal

    def snapshot(self) -> dict:
        d = self._d()
        return {"auto": d["auto"], "instructions": d["instructions"], "deals": d["deals"], "log": d["log"][-30:]}
