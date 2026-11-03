"""
Checkout simulation (STUB). Sends a cryptographically signed fake
`checkout.session.completed` event to the Stripe webhook so the fulfillment loop
can be tested without the Stripe dashboard.

Extra dependency (not in requirements.txt): `pip install requests`.

Config (environment):
    STRIPE_WEBHOOK_URL     default "http://localhost:7071/api/stripe-webhook"
    STRIPE_WEBHOOK_SECRET  default "whsec_test_secret_key"; must equal the secret the
                           running function uses, or the listener returns 400.

Run:  export STRIPE_WEBHOOK_SECRET="whsec_test_secret_key"
      python simulation_tests/simulate_stripe_payment.py
"""
import os

FUNCTION_WEBHOOK_URL = os.environ.get("STRIPE_WEBHOOK_URL", "http://localhost:7071/api/stripe-webhook")
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "whsec_test_secret_key")


def build_event(customer_email: str, session_id: str, amount_total_cents: int = 49900) -> dict:
    """TODO: return the event dict:
        {"id": "evt_<10 hex>", "object": "event", "api_version": "2023-10-16",
         "created": <unix ts>, "type": "checkout.session.completed",
         "data": {"object": {"id": session_id, "object": "checkout.session",
                  "amount_total": amount_total_cents, "currency": "usd",
                  "customer_details": {"email": customer_email, "name": "<name>"},
                  "payment_status": "paid", "status": "complete"}}}
    Session ids look like "cs_test_<uuid hex>"; emails like "buyer_<6 hex>@nycorporatefirm.com".
    """
    raise NotImplementedError


def sign_payload(payload: str, secret: str, timestamp: str) -> str:
    """TODO: HMAC-SHA256 (key = secret) over f"{timestamp}.{payload}", hex digest;
    return the header value f"t={timestamp},v1={digest}".
    The payload must be serialized with json.dumps(..., separators=(",", ":")) and the
    SAME bytes must be sent in the request body, or verification fails."""
    raise NotImplementedError


def main() -> None:
    """TODO: build event -> sign -> requests.post(FUNCTION_WEBHOOK_URL, data=payload,
    headers={"Content-Type": "application/json", "Stripe-Signature": <header>}, timeout=15).
    Print the HTTP status: 200 = accepted; anything else = print response.text and remind
    the user that STRIPE_WEBHOOK_SECRET must match the function's."""
    raise NotImplementedError


if __name__ == "__main__":
    main()
