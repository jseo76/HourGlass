# Legal Software Enterprise (skeleton)

A set of "offices" run by Azure AI Foundry agents, plus a fulfillment loop that
turns a Stripe payment into a delivered license key.

**Stack (from the plan):** Python 3.11, Azure Functions (v2 model), FastAPI,
Azure AI Foundry (`azure-ai-projects`), Cosmos DB, Application Insights /
Log Analytics, Stripe, SendGrid, Service Bus, GitHub Actions.

**Org model (from the plan):** you -> Global CRO -> a Direct Report manager agent per office
-> worker agents (Office A: Opportunist + Skeptic; Office B: SDR + Closer + QA Verifier;
Office C: Architect + Designer + Coder + Tester). Office D is a meta-office that rewrites
other agents' prompts. System prompts the plan provides are in
`agent_prompts.md`.

## Structure

```
LegalSoftwareEnterprise/
├── function_app.py                  # Functions entry point; registers the office blueprints
├── office_a_sourcing_functions.py   # STUB: Opportunist vs Skeptic market debate
├── office_b_sales_functions.py      # CORE webhook (implemented) + sales cron / handoff (stubs)
├── office_c_engineering_functions.py# STUB: manager flow + 4-agent build pipeline
├── db_state_synchronizer.py         # STUB: Cosmos change feed -> GlobalRevenueState
├── office_d_training_functions.py   # STUB: self-healing prompt pipeline
├── legal_documents_functions.py     # STUB: Legal Document Specialist (drafts templates)
├── lead_generation_functions.py     # STUB: compliant public B2B lead scraping
├── document_writer.py               # STUB: writes .docx/.pdf templates
├── compliance.py                    # STUBS: personal-email filter, robots.txt, CAN-SPAM, opt-outs
├── database_manager.py              # Cosmos: transaction logging (implemented); leads (stubs)
├── delivery_engine.py               # CORE: SendGrid delivery (implemented)
├── telemetry_logger.py              # STUB: App Insights logging
├── dashboard_app.py                 # STUB: FastAPI command center
├── models.py                        # Data models
├── agent_prompts.md                 # System prompts the plan provides (deploy in AI Foundry)
├── simulation_tests/
│   ├── simulate_enterprise_run.py   # STUB: mock B2B lead arrivals
│   └── simulate_stripe_payment.py   # STUB: signed Stripe checkout sender
├── .github/workflows/azure-deploy.yml  # CI/CD (as in the plan)
├── requirements.txt, host.json, local.settings.json.example, .gitignore
```

## How the pieces connect

- **Office A (sourcing).** `POST /api/scout-market` runs an Opportunist vs Skeptic debate
  on a market-data dump and returns the transcript. Nothing downstream consumes it yet.
- **Office B (sales + fulfillment).** A daily timer (08:00) has the CRO agent draft
  outreach to uncontacted leads (`Leads` container); a QA Verifier agent checks each
  draft (no legal advice, unsubscribe placeholder, tone) and the lead becomes `contacted`
  or `flagged_by_qa`. Interested prospects arrive on
  the `hot-sales-leads` Service Bus queue and go to the closer agent with a checkout
  link. When Stripe reports `checkout.session.completed`, the webhook
  (`/api/stripe-webhook`) verifies the signature, writes the payment to the
  `Transactions` container, generates a license key, and `delivery_engine` emails it.
  **This webhook path is the implemented core.**
- **Office C (engineering).** Two endpoints: `POST /api/manage-engineering-flow` (the
  Direct Report loops coder -> tester up to 3 times, then reports to the CRO) and
  `POST /api/build-feature` (a single pass: architect -> designer -> coder -> tester).
- **Legal documents.** `POST /api/draft-legal-template` has the Legal Document Specialist agent
  draft a template (pleading, NDA, SaaS agreement) and `document_writer.py` saves it as .docx/.pdf.
  Templates only, marked for attorney review (the plan's unauthorized-practice-of-law warning).
- **Lead generation.** `POST /api/find-leads` scrapes only public business directories, honoring
  robots.txt and keeping only generic business addresses (`compliance.py`), and stores them in
  `Leads` as `uncontacted` for Office B's timer.
- **Compliant outreach.** Office B's outreach must skip opted-out recipients and append the CAN-SPAM
  footer (physical address + unsubscribe link) in code, in addition to the QA agent's check.
- **Change feed.** When a document lands in `Transactions`, `db_state_synchronizer.py`
  updates `GlobalRevenueState` (latest transaction id, status) for the dashboard.
- **Office D (training).** `POST /api/retrain-agent` asks evaluator and prompter agents
  for a revised system prompt and updates the target agent.
- **Telemetry and dashboard.** Offices call `log_agent_execution`; records land in
  Application Insights. `dashboard_app.py` reads them (KQL) and Cosmos
  `GlobalRevenueState` and renders the command center.

**CrewAI note:** the legal-pipeline plan sketches its agents in CrewAI, but this project is built on
Azure Functions + AI Foundry, so those agents (document drafting, lead generation, outreach) are
Foundry agents here, with their roles in `agent_prompts.md`. Its payments step matches the existing
Stripe webhook; no model handles card data, and the buyer pays on Stripe's hosted Checkout page.

**One structural change from the plan:** each office file defined its own
`func.FunctionApp()`, but Azure Functions loads only one app from `function_app.py`.
They are now Blueprints registered in `function_app.py`. Routes, triggers and names
are unchanged.

## Run locally (core path)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp local.settings.json.example local.settings.json   # fill in values
az login                                             # DefaultAzureCredential for Cosmos
func start
```

Minimum settings for the webhook: `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`,
`SendGridApiKey`, `COSMOS_DB_ENDPOINT`. Test with
`stripe listen --forward-to localhost:7071/api/stripe-webhook`, or implement
`simulation_tests/simulate_stripe_payment.py`. The AI Foundry variables can stay empty until the
agent functions are implemented. Locally, the Service Bus trigger needs
`ServiceBusConnectionString` set to a valid value, or `func start` will report an error
for that one function.

Dashboard: `uvicorn dashboard_app:app --reload`

## Secrets

```bash
az keyvault secret set --vault-name "YourVaultName" --name "SendGridApiKey" --value "SG.your_actual_api_key_here"
az keyvault secret set --vault-name "YourVaultName" --name "StripeSecretKey" --value "sk_test_..."
az keyvault secret set --vault-name "YourVaultName" --name "StripeWebhookSecret" --value "whsec_..."
```

In Azure, point the Function App settings at the vault with Key Vault references, e.g.
`STRIPE_SECRET_KEY = @Microsoft.KeyVault(SecretUri=https://<vault>.vault.azure.net/secrets/StripeSecretKey/)`
(same pattern for `STRIPE_WEBHOOK_SECRET` and `SendGridApiKey`). The app's managed
identity needs read access to the vault's secrets.

## Testing the payment loop

1. `func start`
2. `export STRIPE_WEBHOOK_SECRET="whsec_test_secret_key"` (must match the function's value)
3. `pip install requests && python simulation_tests/simulate_stripe_payment.py`
   (once implemented; it posts a signed $499.00 test checkout to the webhook).

In Azure, expose it to the Function App as the `SendGridApiKey` app setting (a Key Vault reference works).

## Deploy

Push to `main`; `.github/workflows/azure-deploy.yml` publishes to the Function App
`LegalSoftwareEnterpriseApps` and the Web App `LegalSoftwareHQDashboard`. Needs the
`AZURE_CREDENTIALS` GitHub secret. TODO: the Web App needs a startup command such as
`uvicorn dashboard_app:app --host 0.0.0.0 --port 8000`.

## TODO summary

- Implement the Office B timer and handoff, Office C, Office D, telemetry, dashboard, and the lead functions in `database_manager.py` (each file lists known bugs in the original code).
- Replace placeholders: `FROM_EMAIL` (verified SendGrid sender), the download URL in `delivery_engine.py`, and the checkout link in the closer prompt.
- Implement `simulation_tests/simulate_stripe_payment.py`.
- Implement `compliance.py`, `document_writer.py`, `legal_documents_functions.py` and
  `lead_generation_functions.py`. Don't enable real outreach until the CAN-SPAM footer, opt-out
  check and personal-email filter work, and add a dry-run mode.
- Decide where generated documents are stored (Blob Storage suggested), where opt-outs are stored,
  and what the buyer receives after paying (license key, document package, or both).
- Have a lawyer review the document-drafting and outreach features before real use; the plan itself
  flags unauthorized-practice-of-law, privacy (GDPR/CCPA) and CAN-SPAM risks.
