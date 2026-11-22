# AGENTS.md — instructions for AI coding agents (OpenAI Codex, GPT models, etc.)

You are working on **The Office**, a control room for AI agents that build products, invoice
for them, and take payment through a real processor into a crypto treasury.

## What actually earns money

Only three things in this repo have a path to real money, and they are the parts to protect:

- **`product_builder` (Coder)** — the one agent that produces a real, downloadable artifact.
  It writes to `python/workspace/product_builder/mvp/<slug>/`.
- **`ledger.py`** — creates the invoice that a checkout charges against.
- **`coinbase_business.py`** — Coinbase Business Checkout. Verified live: a signed request to
  `GET https://business.coinbase.com/api/v1/checkouts` returns 200. Money only moves when a
  customer pays a checkout link; nothing here can send funds on its own.

Everything else that used to sit alongside these (Closer, Support, Retention, Campaigns,
Watchdog, and the lead/outreach plugins) reached the outside world only through a `DryRun*`
or stub adapter in `adapters.py`, so it could not produce a dollar. Those were removed rather
than left to consume model credits. **Do not reintroduce a component whose only output path is
a stub** — if it cannot reach a real person or a real payment, it is a simulation, and running
it costs money for nothing.

## What is still missing (do not claim otherwise)

The chain is build -> download -> charge. **Nothing yet asks a human to pay.** There is no step
that finds a real prospect, no live outbound channel, and no marketplace listing. A built
product is not a sale. `python/agents.d/` holds the owner's own agents (Codie, Julian, Nerd and
others) with the real business brief; they are configuration, not a working sales pipeline.

## Map

- `html/` — the UI. Six self-contained, offline pages, one per room: `The Office.html`
  (The Docket, the master design), `The Office1/2.html` (Office 1, Office 2),
  `The Cockpit.html`, `The Lobby.html` (The Lab), `The Counsel.html` (Chambers).
  They are a self-unpacking bundler page: the real app lives in a
  `<script type="__bundler/template">` JSON blob and needs JavaScript to render, so a plain
  HTML fetch looks trivial. Treat them as the visual spec. The owner's design language is the
  palette set in `tools/room_theme.py`.
- `tools/` — page build scripts:
  - `room_theme.py` — recolours the master into a room's palette. Holds `PALETTES`, the locked
    `SEMANTIC` accents, `load_template`, `remap`, `write_room`.
  - `room_build.py` — patches the master (rail entries, product/health fetchers, room titles),
    then re-themes the rooms from the patched master. Fails loudly if an anchor is missing.
- `python/office/` — the real engine:
  - `agents.py` agent specs + provider-neutral `AgentRunner` function-tool loop; also the
    `SAFETY` rules and the `DESIGN` visual language given to any agent that writes files.
    `model_clients.py` and `anthropic_responses.py` adapt supported model APIs.
  - `tools.py` function tools (JSON schema + Python). Add tools here. Writes are UTF-8.
  - `limits.py` per-agent caps (searches/day, queries/day, spend/week, spend/month) — owner
    password to change/bypass.
  - `ledger.py` invoices, reminders, sweeps to the treasury wallet (approval above
    SWEEP_AUTO_APPROVE_USD).
  - `coinbase_business.py` Coinbase Business Checkout links and webhook signature verification.
  - `library.py` templates in `python/data/templates/<agent>/<folder>/<name>.json`.
  - `outline.py` goal outlines (2 spaces per nesting level). Load-bearing: `complete_step`
    depends on it, and `complete_step` is in the Coder's tool list.
  - `hub.py` wires the surviving pieces together.
  - `seed.py` demo data.
  - `adapters.py` all outside-world I/O. Only the wallet and search adapters remain; DryRun by
    default.
  - `problems.py` the "nothing fails silently" registry. It backs `/api/health`.
  - `server.py` FastAPI endpoints used by the UI.
- `python/office/plugins.py` plugin loader (tools/events/agents/templates/adapters from
  `python/plugins/*/plugin.json`), `events.py` event bus, `sdk.py` decorators for Python
  plugins. Full guide: `PLUGINS.md`.
- `python/agents.d/` agents as JSON/YAML (no code) — **the owner's own team; treat as
  owner-authored content and do not bulk-edit or delete.**
- `python/run.py` CLI. `python/tests/` pytest.

## Hard rules

1. **Never** call a wallet, payment or refund API outside the approval flow in `ledger.py`.
   Never remove the password check in `security.require`.
2. **Never** weaken or bypass `LimitGuard` without the owner password.
3. All outbound I/O goes through `adapters`; keep `DRY_RUN=1` the default.
4. Agents may only write inside `python/workspace/<agent>/`.
5. Outreach must be truthful and include a way to opt out where the law requires it.
6. **Nothing may fail silently.** Report errors through `problems.record` so `/api/health` shows
   them, and verify a tool's effect rather than trusting its description.
7. **`/api/health` must not report `ok` while no work is running.** It reports load failures and
   idleness separately; do not collapse them back into a single green flag.

## Extending (prefer this over editing core)

- New agent -> JSON in `python/agents.d/` or `plugins/<id>/agents/`.
- New tool / hook / integration -> a plugin folder (`python run.py plugin-new <id> --lang python|node|http|bash`).
- Plugins must declare the minimum permissions they need. Never add a plugin path around limits,
  approvals or passwords.

## Conventions

- Python 3.10+, standard library first, type hints, small modules.
- Every file read/write passes `encoding="utf-8"`. The platform default is cp1252 on Windows and
  silently corrupts any non-ASCII character an agent writes into a product a customer downloads.
- State is JSON in `python/data/state.json` via `store.get/put`. Keep that interface if you swap
  in a database.
- New agent = add an `AgentSpec` to `AGENTS` + a template folder under `data/templates/<agent>/`.
- New tool = `@tool(...)` in `tools.py` and list its name in the agent spec.

## Run & test

```
cd python && pip install -r requirements.txt && cp .env.example .env
python run.py set-password
pytest -q
python run.py seed && python run.py serve
```

Cleanup from the 2026-11 trim is reversible: `git checkout pre-cleanup-2026-11-21 -- <path>`.
