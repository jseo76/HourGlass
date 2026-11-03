"""
Legal Document Specialist (STUB).

An AI Foundry agent drafts legal document templates (pleadings, NDAs, SaaS agreements) in
standard legal formatting; document_writer.py turns the text into a file.
Prompt/role: see agent_prompts.md. Registered in function_app.py.

The plan's CrewAI "Legal Document Agent" is implemented here as an AI Foundry agent like the other
offices, since this project's stack is Azure Functions + AI Foundry, not CrewAI.
"""
import azure.functions as func

bp = func.Blueprint()


def _get_ai_client():
    """TODO: AIProjectClient.from_connection_string(credential=DefaultAzureCredential(),
    conn_str=os.environ["AZURE_AIFOUNDRY_CONNECTION_STRING"]). Lazy + cached.
    Env needed: LEGAL_DOC_AGENT_ID."""
    raise NotImplementedError


@bp.route(route="draft-legal-template", methods=[func.HttpMethod.POST])
def draft_legal_template(req: func.HttpRequest) -> func.HttpResponse:
    """POST {"document_type": "NDA" | "pleading" | "SaaS agreement" | ..., "details": "..."}.

    TODO: parse JSON body; on ValueError return 400.
    TODO: create a thread, send a message asking for a TEMPLATE of document_type using `details`;
          run LEGAL_DOC_AGENT_ID; wait for completion (shared polling helper with timeout).
    TODO: take the newest assistant message as the text; document_writer.write_template(...).
    TODO: return 200 {"status": "drafted", "title": ..., "file": <location>};
          on a failed run log_agent_execution("Legal_Documents", agent id, "FAILED", ...) and return 500.
    TODO: guardrail: the agent produces templates for a licensed attorney's review, never advice on
          a specific client's matter (UPL risk; the plan's own warning). Reject requests that
          describe a specific person's legal situation, or have the agent refuse them.
    TODO: decide who consumes the files: the plan says a Stripe webhook should "deliver the software
          license or document package", so delivery_engine.py may need to attach these templates.

    Known issues to avoid (same pattern as the other offices' plan code): import `time` at module
    level, and read the newest message from the thread's message list rather than treating the
    list as one object.
    """
    raise NotImplementedError
