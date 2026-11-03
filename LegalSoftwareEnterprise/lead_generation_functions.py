"""
Compliant lead generation (STUB): finds public B2B contacts and feeds the `Leads` container,
which Office B's 08:00 timer then works through.
Role from the plan: "B2B Lead Generation Specialist". Registered in function_app.py.
"""
import azure.functions as func

bp = func.Blueprint()


@bp.route(route="find-leads", methods=[func.HttpMethod.POST])
def find_leads(req: func.HttpRequest) -> func.HttpResponse:
    """POST {"query": "<who to look for, e.g. small firms in a region>"}.

    TODO: parse JSON body; on ValueError return 400.
    TODO: search PUBLIC B2B directory listings and company pages with Firecrawl (env
          FIRECRAWL_API_KEY); the plan also names Apify and Puppeteer as alternatives.
          Before each fetch: compliance.robots_txt_allows(url).
    TODO: extract company, generic business email, and source_url for each result; then
          compliance.filter_leads(...) so personal addresses never reach the database
          (GDPR/CCPA concern in the plan).
    TODO: optionally have the LEAD_GEN_AGENT_ID agent qualify each lead (type, location,
          friction points) to fill models.Lead.
    TODO: write each lead to the Leads container with status "uncontacted" and skip emails that
          already exist ("so they are not processed twice"); add a helper in database_manager.py.
    TODO: return 200 {"found": n, "stored": m}.
    """
    raise NotImplementedError
