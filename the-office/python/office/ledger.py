"""Ledger — the accountant agent's books: invoices, reminders, and sweeping paid money into the crypto treasury.
Sweeps above SWEEP_AUTO_APPROVE_USD wait for the owner's password."""
import time
import uuid
from datetime import date, timedelta

from . import config, events, store
from .adapters import DryRunWallet
from .security import require


class Ledger:
    def __init__(self, wallet=None):
        self.wallet = wallet or DryRunWallet()

    def _d(self):
        return store.get("ledger", {"invoices": [], "pending_sweep": None, "transfers": [], "next": 143})

    def _w(self, d):
        store.put("ledger", d)

    def invoices(self) -> list:
        return self._d()["invoices"]

    def create_invoice(self, client: str, amount: float, source_agent: str, due_days: int = 7, email: str = "") -> dict:
        d = self._d()
        inv = {"id": f"INV-{d['next']:04d}", "client": client, "email": email, "amount": round(amount, 2),
               "source_agent": source_agent, "status": "sent", "issued": date.today().isoformat(),
               "due": (date.today() + timedelta(days=due_days)).isoformat(), "paid_at": None, "swept": False,
               "reminders": 0, "checkout_url": ""}
        from . import coinbase_business
        if coinbase_business.configured():
            try:
                co = coinbase_business.create_checkout(amount, f"Invoice {inv['id']} for {client}", {"invoice_id": inv["id"]})
                inv["checkout_url"] = co.get("url", "")
            except Exception as e:
                events.emit("invoice.checkout_failed", {"invoice_id": inv["id"], "error": str(e)})
        d["next"] += 1
        d["invoices"].append(inv)
        self._w(d)
        events.emit("invoice.created", inv)
        return inv

    def mark_paid(self, inv_id: str) -> dict:
        d = self._d()
        for inv in d["invoices"]:
            if inv["id"] == inv_id:
                inv["status"], inv["paid_at"] = "paid", time.strftime("%Y-%m-%d %H:%M")
        self._w(d)
        paid = next(i for i in d["invoices"] if i["id"] == inv_id)
        events.emit("invoice.paid", paid)
        return paid

    def overdue(self) -> list:
        today = date.today().isoformat()
        return [i for i in self.invoices() if i["status"] != "paid" and i["due"] < today]

    def remind(self, inv_id: str) -> None:
        d = self._d()
        for inv in d["invoices"]:
            if inv["id"] == inv_id:
                inv["reminders"] += 1
        self._w(d)

    def unswept_total(self) -> float:
        return round(sum(i["amount"] for i in self.invoices() if i["status"] == "paid" and not i["swept"]), 2)

    def request_sweep(self) -> dict:
        amount = self.unswept_total()
        if amount <= 0:
            return {"status": "nothing_to_sweep"}
        if amount <= config.SWEEP_AUTO_APPROVE_USD:
            return self._execute(amount)
        d = self._d()
        d["pending_sweep"] = {"id": uuid.uuid4().hex[:8], "amount": amount, "requested": time.strftime("%Y-%m-%d %H:%M")}
        self._w(d)
        events.emit("sweep.pending", d["pending_sweep"])
        return {"status": "pending_approval", **d["pending_sweep"]}

    def approve_sweep(self, password: str) -> dict:
        require(password)
        p = self._d()["pending_sweep"]
        if not p:
            return {"status": "nothing_pending"}
        return self._execute(p["amount"])

    def hold_sweep(self) -> None:
        d = self._d()
        d["pending_sweep"] = None
        self._w(d)

    def _execute(self, amount: float) -> dict:
        if not config.TREASURY_WALLET:
            return {"status": "error", "error": "TREASURY_WALLET not set in .env"}
        tx = self.wallet.send(amount, config.TREASURY_WALLET, config.TREASURY_NETWORK, memo="Ledger sweep")
        d = self._d()
        for inv in d["invoices"]:
            if inv["status"] == "paid" and not inv["swept"]:
                inv["swept"] = True
        d["pending_sweep"] = None
        d["transfers"].append({"amount": amount, "tx": tx, "to": config.TREASURY_WALLET, "at": time.strftime("%Y-%m-%d %H:%M")})
        self._w(d)
        events.emit("sweep.executed", {"amount": amount, "tx": tx, "to": config.TREASURY_WALLET})
        return {"status": "executed", "amount": amount, "tx": tx}

    def snapshot(self) -> dict:
        inv = self.invoices()
        return {"outstanding": round(sum(i["amount"] for i in inv if i["status"] != "paid"), 2),
                "unswept": self.unswept_total(), "pending_sweep": self._d()["pending_sweep"],
                "invoices": inv[-50:], "transfers": self._d()["transfers"][-20:],
                "treasury_wallet": config.TREASURY_WALLET, "treasury_network": config.TREASURY_NETWORK}
