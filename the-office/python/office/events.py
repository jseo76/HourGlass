"""Event bus. Core modules emit events; plugins (any language) react to them.

Events are queued by emit() and delivered by flush(), after the core operation that caused them has finished
saving. Hub.tick(), every API request and every agent run call flush() for you.

Subscribe with a pattern: an exact name ("deal.won"), a prefix ("deal.*") or everything ("*")."""
import time

from . import store

EVENTS = {
    "lead.added": "Customer Finder saved a qualified lead (score 70+)",
    "deal.updated": "Closer sent the next message on a deal",
    "deal.replied": "A lead replied",
    "deal.won": "A deal was signed",
    "invoice.created": "Ledger created an invoice",
    "invoice.checkout_failed": "Couldn't create a Coinbase Business checkout link for an invoice",
    "invoice.paid": "An invoice was paid",
    "sweep.pending": "A sweep is waiting for owner approval",
    "sweep.executed": "Money was swept to the treasury wallet",
    "ticket.opened": "A support ticket arrived",
    "ticket.updated": "Support handled a ticket",
    "ticket.escalated": "A ticket needs the owner",
    "ticket.resolved": "A ticket was resolved",
    "campaign.published": "Marketing published content",
    "ads.pending": "An ad budget waits for approval",
    "ads.live": "Ads launched",
    "retention.action": "Retention sent (or queued) a check-in / save / win-back / upsell",
    "limit.hit": "An agent hit a usage cap",
    "alert": "Watchdog raised an alert",
}

_handlers: list = []   # (pattern, source, fn(event, payload))
_queue: list = []
_flushing = False


def on(pattern: str, fn, source: str = "core") -> None:
    _handlers.append((pattern, source, fn))


def clear(source: str | None = None) -> None:
    """Remove handlers from one source (plugin id), or every non-core handler."""
    global _handlers
    _handlers = [h for h in _handlers if (h[1] != source if source else h[1] == "core")]


def _match(pattern: str, event: str) -> bool:
    return pattern == "*" or pattern == event or (pattern.endswith(".*") and event.startswith(pattern[:-1]))


def emit(event: str, payload: dict | None = None) -> None:
    _queue.append((event, payload or {}))


def flush(limit: int = 1000) -> int:
    """Deliver queued events. Handlers may emit more events; they're delivered in the same flush."""
    global _flushing
    if _flushing:
        return 0
    _flushing = True
    n = 0
    log = []
    try:
        while _queue and n < limit:
            event, payload = _queue.pop(0)
            n += 1
            delivered = []
            for pattern, source, fn in list(_handlers):
                if not _match(pattern, event):
                    continue
                try:
                    fn(event, payload)
                    delivered.append(source)
                except Exception as e:  # a broken plugin must never break the core
                    delivered.append(f"{source}!{type(e).__name__}: {e}")
            log.append({"t": time.strftime("%Y-%m-%d %H:%M:%S"), "event": event,
                        "id": payload.get("id"), "delivered": delivered})
    finally:
        _flushing = False
        if log:
            store.put("event_log", (store.get("event_log", []) + log)[-1000:])
    return n
