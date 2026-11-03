"""
Office B - Sales & Fulfillment.

CORE (fully implemented): `stripe_webhook_listener`
    verify Stripe signature -> log transaction to Cosmos DB -> generate license
    key -> email it via SendGrid.

STUBS: `daily_outbound_cron` (CRO outreach) and `sdr_to_closer_handoff_trigger`.
"""
import json
import logging
import os
import uuid

import azure.functions as func
import stripe

from database_manager import log_successful_transaction
from delivery_engine import deliver_software_package

bp = func.Blueprint()

stripe.api_key = os.environ["STRIPE_SECRET_KEY"]
endpoint_secret = os.environ["STRIPE_WEBHOOK_SECRET"]

# stripe.error was removed in newer stripe-python releases; support both.
SignatureVerificationError = getattr(stripe, "SignatureVerificationError", None) or stripe.error.SignatureVerificationError


# ---------------------------------------------------------------------------
# Azure AI Foundry client (used by the stub agents below)
# ---------------------------------------------------------------------------
def _get_ai_client():
    """TODO: build and cache AIProjectClient.from_connection_string(
        credential=DefaultAzureCredential(),
        conn_str=os.environ["AZURE_AIFOUNDRY_CONNECTION_STRING"]).
    Lazy so the webhook still loads when AI Foundry isn't configured locally."""
    raise NotImplementedError


def _wait_for_run(client, thread_id: str, run):
    """TODO: poll client.agents.get_run(...) every 1s while status in
    ["queued", "in_progress"]; return the final run. Add a timeout."""
    raise NotImplementedError


# ---------------------------------------------------------------------------
# STUB: daily outbound sales (08:00 daily)
# ---------------------------------------------------------------------------
@bp.timer_trigger(schedule="0 0 8 * * *", arg_name="myTimer")
def daily_outbound_cron(myTimer: func.TimerRequest) -> None:
    """For each uncontacted lead: the SALES_CRO agent drafts a B2B outreach email, the QA
    Verifier agent checks it, and the lead is marked 'contacted' or 'flagged_by_qa'.
    Env: SALES_CRO_AGENT_ID, QA_VERIFIER_AGENT_ID.

    TODO: log "Launching Autonomous Multistage Pipeline"; leads = get_uncontacted_leads().
    TODO: per lead (log id + email):
      STAGE 1, CRO: new thread; prompt f"Analyze this profile: {json.dumps(lead)}. Generate a
          B2B sales outreach email selling our legal formatting software." -> run SALES_CRO ->
          _wait_for_run. If not completed: log error and `continue` to the next lead.
          generated_email = newest assistant message.
      STAGE 2, QA: NEW thread; prompt: review the draft (quoted) against 3 rules:
          1) claims to provide legal advice? (violates UPL)
          2) includes a clear placeholder for an unsubscribe option? (violates CAN-SPAM)
          3) tone professional and appropriate for legal personnel?
          Reply strictly as JSON with keys "passed" (bool), "reason" (short), "sanitized_email"
          (final polished draft with fixes). Run QA_VERIFIER -> wait -> json.loads.
      DECISION: passed is True -> send qa_decision["sanitized_email"], then
          update_lead_status(lead, "contacted"); otherwise log the reason and
          update_lead_status(lead, "flagged_by_qa"). On JSONDecodeError log an error.
    TODO: send the email. The plan leaves this open ("Run free outbound delivery logic here",
          an earlier version suggests smtplib or a free email tool) and never sends it. Today a
          passed draft is marked 'contacted' with nothing actually sent, so decide the sender
          (SendGrid is already used in delivery_engine.py) before implementing.
    TODO: log_agent_execution("Office_B_Sales", <agent id>, "SUCCESS" / "FAILED") per lead.
    TODO: CAN-SPAM (compliance.py): before sending, skip suppressed or non-business recipients
          (compliance.is_suppressed / is_allowed_business_email) and append
          compliance.build_can_spam_footer(lead email) to every email. Do this in code rather than
          relying on the QA agent's unsubscribe check. Also add a dry-run switch so tests never email
          real people.

    Known issues in the plan's version (fix when implementing):
      - `time` is imported inside the CRO polling loop only; if the run is already complete
        the QA loop raises NameError. Import at module level.
      - `messages.data.content.text.value` indexes a list as an object.
      - The QA Verifier has no system prompt in the plan; it only gets the inline rules above.
      - Leads are processed one at a time and the loop is unbounded; a large lead pool can
        exceed the function timeout.
    """
    raise NotImplementedError


# ---------------------------------------------------------------------------
# STUB: SDR -> closer handoff (Service Bus queue "hot-sales-leads")
# ---------------------------------------------------------------------------
@bp.service_bus_queue_trigger(arg_name="msg", queue_name="hot-sales-leads", connection="ServiceBusConnectionString")
def sdr_to_closer_handoff_trigger(msg: func.ServiceBusMessage) -> None:
    """Hand an interested prospect to the CLOSER agent.

    TODO: lead_data = json.loads(msg.get_body().decode("utf-8"))
    TODO: log "Closer Intercept: Received intent signal from Lead: {email}".
    TODO: create thread; prompt: the prospect has expressed interest in purchasing our legal
          software; include f"Interaction Profile: {json.dumps(lead_data)}"; "Draft the final
          transactional email response answering their technical/pricing questions, and append our
          secure payment processing URL cleanly: <STRIPE_CHECKOUT_URL>"
          (the plan hardcodes https://stripe.com as a placeholder).
    TODO: run with os.environ["CLOSER_AGENT_ID"], wait, log SUCCESS on completion.
    TODO: on completion read the newest assistant message (final_pitch) and SEND it to the
          prospect. The plan only logs "Executed closing checkout transaction delivery" and
          sends nothing; "(e.g., mail delivery API or SMTP)" is left open.
    NOTE: the plan's `messages.data[0]` is only the newest message if the API returns newest-first;
          verify the ordering.
    """
    raise NotImplementedError


# ---------------------------------------------------------------------------
# CORE: Stripe webhook -> log -> license -> deliver
# ---------------------------------------------------------------------------
def generate_license_key() -> str:
    """Unique license key, format LGL-ACTIVATE-XXXXXXXXXXXXXXXX."""
    return f"LGL-ACTIVATE-{uuid.uuid4().hex[:16].upper()}"


@bp.route(route="stripe-webhook", methods=[func.HttpMethod.POST])
def stripe_webhook_listener(req: func.HttpRequest) -> func.HttpResponse:
    payload = req.get_body().decode("utf-8")
    sig_header = req.headers.get("Stripe-Signature")

    # Reject unsigned or forged requests.
    try:
        event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
    except (ValueError, SignatureVerificationError):
        return func.HttpResponse(status_code=400)

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        customer_email = session.get("customer_details", {}).get("email")
        amount_paid = session.get("amount_total") / 100
        session_id = session.get("id")

        # 1. Record the verified payment in Cosmos DB (status: pending_delivery)
        log_successful_transaction(customer_email, session_id, amount_paid)
        logging.info(f"Stored verified transaction {session_id} to database.")

        # 2. Generate a unique license key
        generated_license = generate_license_key()

        # 3. Email the license + download link
        delivery_success = deliver_software_package(customer_email, generated_license, session_id)

        if delivery_success:
            logging.info(f"Completed order loop for {customer_email}.")
        else:
            logging.warning(
                f"Transaction {session_id} logged, but delivery to {customer_email} failed. "
                "Flagged for manual support."
            )

    return func.HttpResponse(status_code=200)
