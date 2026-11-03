"""
Office A - Capital & Sourcing (STUB).

An Opportunist agent pitches a market opportunity and a Skeptic agent red-teams it
inside one shared thread. Prompts for both: see agent_prompts.md.

The plan's file tree has no Office A file; this module name follows the office_X_*
pattern. Registered in function_app.py.
"""
import azure.functions as func

bp = func.Blueprint()


def _get_ai_client():
    """TODO: AIProjectClient.from_connection_string(credential=DefaultAzureCredential(),
    conn_str=os.environ["AZURE_AIFOUNDRY_CONNECTION_STRING"]). Lazy + cached.
    Env needed: OPPORTUNIST_AGENT_ID, SKEPTIC_AGENT_ID."""
    raise NotImplementedError


@bp.route(route="scout-market", methods=[func.HttpMethod.POST])
def evaluate_new_market_opportunity(req: func.HttpRequest) -> func.HttpResponse:
    """POST {"market_data_dump": "..."}; returns the Opportunist/Skeptic debate transcript.

    TODO: log "Initiating Autonomous Sourcing Debate".
    TODO: parse JSON body; on ValueError return 400 "Invalid raw data input."
    TODO: create one shared debate thread.
    TODO: PHASE 1: message "Analyze this market segment and write an initial investment proposal:
          {market_data_dump}" -> run OPPORTUNIST -> wait.
    TODO: PHASE 2: message "Critique the proposal above. Identify the top 3 fatal flaws and
          regulatory blindspots." -> run SKEPTIC -> wait.
    TODO: PHASE 3: if the Skeptic run completed, list the messages oldest-first and build
          debate_log = [{"agent": msg.role, "argument": <text of the message>}];
          return 200 {"status": "reviewed", "history": debate_log}.
    TODO: otherwise return 500 "Agentic conversation timed out or failed."
    TODO: save debate_log to Cosmos DB "for executive audit" (the plan leaves this as a TODO and
          names no container; decide one, e.g. a new "Debates" container, before implementing).

    Known issues in the plan's version (fix when implementing):
      - `time` is imported inside the first loop only; the second loop raises NameError.
      - `msg.content.text.value` indexes a list as an object (content is a list of parts).
      - "agent" is set to msg.role, which is "user" or "assistant", so the transcript can't tell the
        Opportunist from the Skeptic. Record which agent produced each reply (e.g. by assistant id).
      - Nothing connects the Skeptic's verdict to any later step; the plan stops at returning it.
    """
    raise NotImplementedError
