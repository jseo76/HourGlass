"""Verify and record Stripe webhook events without trusting the browser.

The endpoint integration can call ``handle_webhook(payload, signature, secret)``.
It deliberately uses only the standard library and stores processed event IDs in
the Opportunity Lab workspace, making retries idempotent.
"""
import hashlib
import hmac
import json
import time

from office import config


TOLERANCE_SECONDS = 300


def _events_path():
    return config.WORKSPACE / "stripe_webhook_events.json"


def _read_events():
    path = _events_path()
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _write_events(events):
    path = _events_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(events, indent=2), encoding="utf-8")


def _signature_matches(payload, signature, secret, now=None):
    """Validate Stripe-Signature's timestamp and v1 HMAC signature."""
    if not signature or not secret:
        return False
    fields = {}
    for item in signature.split(","):
        key, sep, value = item.partition("=")
        if sep:
            fields.setdefault(key, []).append(value)
    try:
        timestamp = int(fields["t"][0])
    except (KeyError, TypeError, ValueError):
        return False
    current = int(time.time() if now is None else now)
    if abs(current - timestamp) > TOLERANCE_SECONDS:
        return False
    signed = f"{timestamp}.{payload}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, value) for value in fields.get("v1", []))


def _event_slug(event):
    obj = event.get("data", {}).get("object", {})
    metadata = obj.get("metadata", {})
    return metadata.get("slug") or obj.get("client_reference_id")


def handle_webhook(payload, signature, secret, now=None):
    """Verify one Stripe event and record it once.

    Returns ``duplicate`` for a previously processed event. Unknown valid event
    types are recorded as ``ignored`` so retries remain idempotent.
    """
    if not _signature_matches(payload, signature, secret, now=now):
        return {"ok": False, "error": "invalid Stripe webhook signature"}
    try:
        event = json.loads(payload)
    except json.JSONDecodeError:
        return {"ok": False, "error": "invalid JSON webhook payload"}
    event_id = event.get("id")
    event_type = event.get("type")
    if not event_id or not event_type:
        return {"ok": False, "error": "webhook event requires id and type"}
    events = _read_events()
    if event_id in events:
        return {"ok": True, "status": "duplicate", "event_id": event_id}
    handled = {
        "checkout.session.completed": "checkout_completed",
        "customer.subscription.created": "subscription_created",
        "customer.subscription.updated": "subscription_updated",
        "customer.subscription.deleted": "subscription_deleted",
        "invoice.paid": "invoice_paid",
        "invoice.payment_failed": "invoice_payment_failed",
    }
    status = handled.get(event_type, "ignored")
    record = {"type": event_type, "status": status, "slug": _event_slug(event), "received_at": int(time.time())}
    events[event_id] = record
    _write_events(events)
    return {"ok": True, "status": status, "event_id": event_id, "slug": record["slug"]}