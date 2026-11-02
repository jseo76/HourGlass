# AGENTS.md — instructions for AI coding agents (OpenAI Codex, GPT models, etc.)

You are working on **The Office**, a control room for AI agents that build products, find customers, close sales, invoice, and sweep revenue into a crypto treasury.

## Map
- `html/` — the UI. Two self-contained, offline HTML files (The Office, The Lobby). They currently **simulate** agent activity in the browser. Treat them as the visual spec; `spec/ui-spec.json` describes the layout in words.
- `python/office/` — the real engine:
  - `agents.py` agent specs + provider-neutral `AgentRunner` function-tool loop; `model_clients.py` and `anthropic_responses.py` adapt supported model APIs
  - `tools.py` function tools (JSON schema + Python). Add tools here.
  - `limits.py` per-agent caps (searches/day, queries/day, spend/week, spend/month) — owner password to change/bypass
  - `ledger.py` invoices, reminders, sweeps to the treasury wallet (approval above SWEEP_AUTO_APPROVE_USD)
  - `closer.py` lead pipeline: new → contacted → replied → negotiating → won/lost, using templates
  - `library.py` templates in `python/data/templates/<agent>/<folder>/<name>.json`
  - `outline.py` goal outlines (2 spaces per nesting level)
  - `support.py` (Lobby) ticket desk: triage, macros, auto refunds ≤ REFUND_AUTO_USD, escalations
  - `campaigns.py` (Lobby) content calendar, publish caps, ad budgets > AD_AUTO_APPROVE_USD need approval
  - `retention.py` (Lobby) churn score, check-ins, save offers, win-backs, upsells; discounts > DISCOUNT_MAX_AUTO_PCT need approval
  - `watchdog.py` (Lobby, always on) alerts + morning briefing
  - `hub.py` wires both rooms; `Hub.tick()` is one round of overnight work
  - `seed.py` demo data
  - `adapters.py` all outside-world I/O (wallet, email/SMS, search, publish, ads, refunds, owner alerts). DryRun by default.
  - `server.py` FastAPI endpoints used by the UI
- `python/office/plugins.py` plugin loader (tools/events/agents/templates/adapters from `python/plugins/*/plugin.json`), `events.py` event bus, `sdk.py` decorators for Python plugins. Full guide: `PLUGINS.md`.
- `python/agents.d/` agents as JSON/YAML (no code).
- `python/run.py` CLI. `python/tests/` pytest.

## Hard rules
1. **Never** call a wallet, payment, refund or ads API outside the approval flows in `ledger.py`, `support.py`, `campaigns.py` and `retention.py`. Never remove the password check in `security.require`.
2. **Never** weaken or bypass `LimitGuard` without the owner password.
3. All outbound messages go through `adapters`; keep DRY_RUN=1 the default.
4. Agents may only write inside `python/workspace/<agent>/`.
5. Outreach must be truthful and include a way to opt out where the law requires it.

## Extending (prefer this over editing core)
- New agent → JSON in `python/agents.d/` or `plugins/<id>/agents/`.
- New tool / hook / integration → a plugin folder (`python run.py plugin-new <id> --lang python|node|http|bash`).
- Plugins must declare the minimum permissions they need. Never add a plugin path around limits, approvals or passwords.

## Conventions
- Python 3.10+, standard library first, type hints, small modules.
- State is JSON in `python/data/state.json` via `store.get/put`. Keep that interface if you swap in a database.
- New agent = add an `AgentSpec` to `AGENTS` + a template folder under `data/templates/<agent>/`.
- New tool = `@tool(...)` in `tools.py` and list its name in the agent spec.

## Run & test
```
cd python && pip install -r requirements.txt && cp .env.example .env
python run.py set-password
pytest -q
python run.py seed && python run.py tick
python run.py serve
```
