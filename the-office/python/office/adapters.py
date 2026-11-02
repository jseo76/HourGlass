"""Everything that touches the outside world goes through an adapter.
DRY_RUN=1 (default) uses these DryRun versions: nothing is sent, posted or paid — it's all written to the
'outbox' list in data/state.json so you can review a night's work. Replace them with real providers here."""
import time
import uuid

from . import store


def _log(kind, payload):
    log = store.get("outbox", [])
    log.append({"t": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": kind, **payload})
    store.put("outbox", log[-1000:])


def _id():
    return "dryrun-" + uuid.uuid4().hex[:10]


class DryRunWallet:
    """Crypto treasury. Replace with Coinbase CDP, Circle, or your own signer.
    Keep the approval gate in ledger.py — never let an agent call send() directly."""
    def send(self, amount_usd: float, to_address: str, network: str, memo: str = "") -> str:
        tx = _id()
        _log("wallet", {"amount_usd": amount_usd, "to": to_address, "network": network, "memo": memo, "tx": tx})
        return tx


class DryRunOutbound:
    """Email / SMS / chat replies. Replace with SMTP, Postmark, SendGrid, Twilio, your helpdesk API...
    Follow anti-spam law (CAN-SPAM, GDPR, TCPA): real sender, opt-out, consent for SMS."""
    def send(self, channel: str, to: str, subject: str, body: str) -> str:
        mid = _id()
        _log("message", {"channel": channel, "to": to, "subject": subject, "body": body, "id": mid})
        return mid


class StubSearch:
    """Web search for Customer Finder / Marketing. Replace with Bing, Brave, SerpAPI, Tavily..."""
    def search(self, query: str) -> list:
        return []


class DryRunPublisher:
    """Content publishing. Replace with your CMS (WordPress, Ghost), X, LinkedIn, newsletter tool."""
    def publish(self, channel: str, title: str, body: str, audience: int = 0) -> str:
        pid = _id()
        _log("publish", {"channel": channel, "title": title, "body": body[:4000], "audience": audience, "id": pid})
        return pid


class DryRunAds:
    """Paid ads. Replace with Google Ads / Meta Ads / LinkedIn Ads APIs."""
    def launch(self, name: str, budget_usd: float, targeting: str = "") -> str:
        aid = _id()
        _log("ads", {"name": name, "budget_usd": budget_usd, "targeting": targeting, "id": aid})
        return aid


class DryRunPayments:
    """Refunds. Replace with Stripe (stripe.Refund.create) or your processor."""
    def refund(self, customer: str, amount_usd: float, reference: str) -> str:
        rid = _id()
        _log("refund", {"customer": customer, "amount_usd": amount_usd, "reference": reference, "id": rid})
        return rid


class DryRunNotifier:
    """Alerts to the owner. Replace with a Telegram bot, SMS, email or push."""
    def notify(self, text: str) -> None:
        _log("owner_alert", {"text": text})
        print("[ALERT]", text)
