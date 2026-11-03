"""
Agentic Command Center - FastAPI dashboard (STUB). Deployed to the Azure Web App.

Run locally:  uvicorn dashboard_app:app --reload     (uses `az login` credentials)
"""
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

app = FastAPI(title="Agentic Enterprise Command Center")

# TODO: env: COSMOS_DB_ENDPOINT, AZURE_LOG_ANALYTICS_WORKSPACE_ID
# TODO: one DefaultAzureCredential shared by CosmosClient and azure.monitor.query.LogsQueryClient.
# TODO: database "AgenticEnterprise", container "GlobalRevenueState", partition key "/year_month".
#       Create clients lazily so the module imports without Azure access.

KQL_QUERY = """
AppTraces
| extend Office = tostring(customDimensions.Office)
| extend Agent = tostring(customDimensions.AgentID)
| extend Status = tostring(customDimensions.ExecutionStatus)
| project TimeGenerated, Office, Agent, Status, Message
| order by TimeGenerated desc
| take 10
"""


@app.get("/", response_class=HTMLResponse)
async def get_dashboard(request: Request):
    """Render the dark Tailwind status page ("Agentic Enterprise Command Center").

    TODO: latest GlobalRevenueState doc: SELECT * FROM c ORDER BY c._ts DESC (cross-partition),
          take the FIRST item; fallback {"year_month": "N/A", "system_status": "No Active State"}.
    TODO: run KQL_QUERY (timespan "P1D"); each row is [TimeGenerated, Office, Agent, Status, Message]
          -> {"time", "office", "agent", "status", "details"}; on exception append an error row
          {"time": "Error", "office": "System", "agent": "Dashboard", "status": "FAILED", "details": str(e)}.
    TODO: layout:
          - header: title, subtitle, badge "System State: {system_status}"
          - two cards: "Active Cycle" ({year_month}) and "Last Handled Transaction"
            ({last_processed_transaction_id}, fallback "None logged")
          - table "Direct Report Activity Logs (Azure Monitor)": Office Hub | Manager Agent |
            Status | Operational Status Details; status badge green when "SUCCESS", red otherwise.

    Known issues in the plan's version (fix when implementing):
      - `get_database_if_not_exists` doesn't exist on CosmosClient (use create_database_if_not_exists).
      - The Tailwind <script> URL (https://jsdelivr.net) is not a valid script path.
      - Values are interpolated into HTML unescaped; escape them.
      - `last_processed_transaction_id` is written only by db_state_synchronizer.py (Cosmos change
        feed); until that is implemented and deployed, the card reads "None logged".
      - The status badge is green only for "SUCCESS"; the synchronizer logs "COMPLETED", which
        renders red.
    """
    raise NotImplementedError
