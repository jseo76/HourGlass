"""Coinbase Business Checkout API: crypto (USDC on Base) payment links on invoices, plus webhook
signature verification. Creating a checkout link never moves money — only the customer paying it
does — so this runs regardless of DRY_RUN, same as Ledger.create_invoice. Real calls only happen
when COINBASE_BUSINESS_KEY_NAME/SECRET are set; otherwise configured() is False and callers skip it.

JWT signing uses the official CDP SDK (not hand-rolled PyJWT) because CDP issues two incompatible
key formats — older EC/ES256 (PEM) and newer Ed25519 (base64) — with different claim shapes
(EdDSA tokens use a "uris" list, not a singular "uri"). The SDK detects the key type and builds the
right token; hand-rolling only the ES256 path would silently break for anyone with a newer key."""
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request

from cdp.auth.utils.jwt import JwtOptions, generate_jwt

from . import config

HOST = "business.coinbase.com"


def configured() -> bool:
    return bool(config.COINBASE_BUSINESS_KEY_NAME and config.COINBASE_BUSINESS_KEY_SECRET)


def _build_jwt(method: str, path: str) -> str:
    return generate_jwt(JwtOptions(
        api_key_id=config.COINBASE_BUSINESS_KEY_NAME,
        api_key_secret=config.COINBASE_BUSINESS_KEY_SECRET,
        request_method=method,
        request_host=HOST,
        request_path=path,
        expires_in=120,
    ))


def create_checkout(amount_usd: float, description: str, metadata: dict) -> dict:
    """Create a single-use checkout. Raises on any failure — a broken link should never fail silently,
    since the customer would have no way to pay."""
    if not configured():
        raise RuntimeError("Coinbase Business not configured — set COINBASE_BUSINESS_KEY_NAME/SECRET in .env")
    path = "/api/v1/checkouts"
    body = json.dumps({"amount": f"{amount_usd:.2f}", "currency": "USDC", "description": description,
                        "metadata": {k: str(v) for k, v in metadata.items()}}).encode()
    req = urllib.request.Request(f"https://{HOST}{path}", data=body, method="POST",
                                  headers={"Authorization": f"Bearer {_build_jwt('POST', path)}",
                                           "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Coinbase Business checkout failed: {e.code} {e.read().decode(errors='replace')[:300]}")


def verify_webhook_signature(raw_body: bytes, signature_header: str, max_age_minutes: int = 5) -> bool:
    """Verify X-Webhook-Signature using the v0 field: HMAC-SHA256 over '{timestamp}.{raw_body}'."""
    if not config.COINBASE_BUSINESS_WEBHOOK_SECRET or not signature_header:
        return False
    parts = dict(p.split("=", 1) for p in signature_header.split(",") if "=" in p)
    t, v0 = parts.get("t"), parts.get("v0")
    if not t or not v0:
        return False
    try:
        if abs(time.time() - int(t)) > max_age_minutes * 60:
            return False
    except ValueError:
        return False
    signed_payload = f"{t}.{raw_body.decode('utf-8')}".encode("utf-8")
    expected = hmac.new(config.COINBASE_BUSINESS_WEBHOOK_SECRET.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, v0)
