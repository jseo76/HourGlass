# The Office

A control room for AI agents that make money while you sleep. It has two rooms:

- **The Office** is where the money gets made. Agents build products, find customers, close sales, send invoices and sweep the money into your crypto wallet.
- **The Lobby** is customer-facing. Agents handle marketing, retention and support, and a Watchdog keeps an eye on everything.

```
the-office-kit/
├── README.md            ← you are here
├── AGENTS.md            ← instructions for AI coding agents (OpenAI Codex / GPT) working on this repo
├── PLUGINS.md           ← add agents, tools, hooks and integrations in any language
├── html/
│   ├── The Office.html  ← the money room (open in any browser, works offline)
│   └── The Lobby.html   ← marketing + customer service room
├── spec/ui-spec.json    ← the UI layout described in plain JSON (for models to read)
└── python/
    ├── run.py           ← command line
    ├── requirements.txt · .env.example · pytest.ini
    ├── office/          ← the engine
    ├── plugins/         ← drop-in plugins (one folder + plugin.json each)
    ├── agents.d/        ← agents defined as JSON/YAML files, no code
    ├── data/templates/  ← template folders, one per agent type
    ├── workspace/       ← where agents write files (one folder per agent)
    └── tests/
```

---

## 1. The two parts

| Part | What it is | Status |
|---|---|---|
| **HTML rooms** (`html/`) | The interface: everything you see, click and drag. | A working **simulation** with sample data. It does not call AI or move money. |
| **Python engine** (`python/`) | The real thing. Every agent, limit, approval, template and the overnight loop is programmed in. | Real logic. Money, posts and messages are **dry-run** until you plug in real providers (section 8). |

The two connect through the API in `python/office/server.py` (section 6). `spec/ui-spec.json` maps every screen region so a model can do the wiring for you.

---

## 2. Using the rooms (HTML)

Open `html/The Office.html` in Chrome or Edge. Switch rooms with **The Office | The Lobby** next to the title. Keep both files in the same folder.

**Layout (same in both rooms)**
- **Top bar:** menus · today's number · Pause/Run all agents.
- **Far-left thin bar:** opens the left panel: **Agents** (pick an agent for each slot with **L** / **R**), **Templates**, Projects, Explorer, GitHub.
- **Far-right thin bar:** opens the right panel (see below).
- **Center, 4 columns:**
  1. Left-slot agent's **live browser** (desktop / tablet / mobile)
  2. Left-slot agent's **goal and outline** (objectives, sub-objectives and so on), tests and approvals
  3. Right-slot agent's goal and outline
  4. Right-slot agent's live browser
- **Bottom row:** left agent chat · **terminal** across the middle · right agent chat.
- **Every divider is draggable.**

**Right panels**

| The Office | The Lobby |
|---|---|
| **Accountant AI**: invoices, reminders, auto-sweep to crypto, approve transfer | **Campaigns**: live / scheduled / draft content, auto-publish, approve ad launches |
| **Closer**: on duty when other agents stop, instructions, reach-out templates, deals | **Support desk**: tickets, instructions, macros |
| **Limits & spend**: Customer Finder caps, password-locked | **Limits & spend**: Marketing posts / emails / ad spend, password-locked |
| **Crypto wallet** | |

The demo password in the HTML is **1234**. The real password is the one you set in Python.

---

## 3. Install the engine (Python 3.10+)

```bash
cd the-office-kit/python
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # edit: OPENAI_API_KEY, TREASURY_WALLET, limits
python run.py set-password                             # owner password (stored hashed in data/owner.json)
pytest -q                                              # runs the tests
python run.py seed                                     # demo data for both rooms
python run.py tick                                     # one round of work — watch what every agent does
python run.py serve                                    # http://127.0.0.1:8000  (Office) · /lobby · /docs
```

---

## 4. Command line

| Command | Does |
|---|---|
| `python run.py set-password` | Set or replace the owner password. |
| `python run.py seed` | Demo leads, invoices, tickets, accounts and campaigns. |
| `python run.py tick` | **One round of work across both rooms** (see section 5, "The overnight loop"). |
| `python run.py night --every 300` | Keep doing rounds every 5 minutes, all night. |
| `python run.py status` | What's working, money, deals, tickets, campaigns, and what needs you. |
| `python run.py briefing` | Print the morning briefing now. |
| `python run.py ask <agent> "<task>"` | Give one agent a task. It runs on its configured model provider with its tools. |
| `python run.py templates` | Print all template folders. |
| `python run.py load <path>` | Load a template's goal and outline into its agent. |
| `python run.py serve` | API plus both rooms. |

Agents: `customer_finder`, `product_builder`, `closer`, `ledger`, `marketing`, `retention`, `support`, `watchdog`.

---

## 5. How the engine works

### The overnight loop: `Hub.tick()` (`office/hub.py`)
Each round runs in this order:
1. **Closer.** If Customer Finder or Product Builder isn't working (no active step, or at its limit), Closer does the next sales action.
2. **Ledger** asks to sweep paid invoices to your wallet. Small sweeps run on their own; big ones wait for you.
3. **Support** handles up to 20 tickets.
4. **Marketing** publishes any scheduled posts that are due, within its daily caps.
5. **Retention** sends up to 10 check-ins, upsells or win-back emails.
6. **Watchdog** checks everything and alerts you only about things that need you. It sends a morning briefing once a day at `BRIEFING_HOUR`.

### Agents (`office/agents.py`)
Each agent has a name, a room, a role, a model, a set of tools, and optionally limits. When you give an agent a task, its provider adapter calls Microsoft Foundry, OpenAI, Anthropic Claude, OpenRouter, DeepSeek, xAI Grok, or Google Gemini; `AgentRunner` keeps the same tool loop, sends tool results back, and repeats until it has an answer. Every prompt includes the pinned goal, outline, active step, owner instructions, and safety rules. Set `OFFICE_PROVIDER`/`OFFICE_MODEL` globally or `PROVIDER_<AGENT>`/`MODEL_<AGENT>` per agent (`PROVIDER_CODER`/`MODEL_CODER` aliases `product_builder`). OpenRouter rejects every model id not ending in `:free`. Provider credentials and endpoints are environment variables documented in `python/.env.example`. Token usage still feeds `LimitGuard`; add current non-default prices with `OFFICE_MODEL_PRICES`.

| Room | Agent | Job | Tools |
|---|---|---|---|
| Office | customer_finder | Find and score leads; 70+ go to Closer. **Limited** | search_web, save_lead, files, complete_step |
| Office | product_builder | Build the product into its workspace | files, complete_step |
| Office | closer | Contact leads, close deals | closer_pipeline, closer_step, ledger_status, create_invoice |
| Office | ledger | Invoices, reminders, sweeps | ledger_status, create_invoice, request_sweep |
| Lobby | marketing | Content and campaigns. **Limited** | search_web, create/schedule_campaign, request_ads, campaign_status, files |
| Lobby | retention | Check-ins, save offers, win-backs, upsells | list_at_risk, retention_step |
| Lobby | support | Answer tickets | support_queue, support_step, reply_ticket, resolve_ticket |
| Lobby | watchdog | Monitor and alert, morning briefing | watchdog_check, morning_briefing, status tools |

### The Office modules
- **`limits.py`** counts every search, model call and dollar of spend per day, ISO week and month. Over a cap, the agent stops. Changing a cap or bypassing it needs your password.
  - Customer Finder: searches/day, queries/day, spend/week, spend/month.
  - Marketing: posts/day, emails/day, ad spend/week, ad spend/month.
- **`ledger.py`** goes `create_invoice → mark_paid → request_sweep`. A sweep at or below `SWEEP_AUTO_APPROVE_USD` runs on its own; above that it waits for `approve_sweep(password)`.
- **`closer.py`** runs a pipeline: `new → contacted → replied → negotiating → won / lost`. It sends First touch, then up to 2 Follow-ups, then Breakup; Offer / close goes out after a reply. When a deal is signed, Ledger invoices it.

### The Lobby modules
- **`support.py`** moves each ticket `new → triaged → replied → (waiting) → resolved`.
  - **Triage:** tags each ticket as legal, refund, cancel, billing, bug, how-to or other, marks urgency (high if MRR ≥ 200 or it says "urgent/down"), and reads any refund amount.
  - **Refunds:** up to `REFUND_AUTO_USD` are paid automatically. Bigger refunds and anything legal are escalated to you; approve with `approve_refund(password)`.
  - **Cancellations:** handed to Retention for a save offer.
  - **Auto-resolve:** a ticket is closed after 48 hours with no reply. First replies late past `SUPPORT_SLA_MIN` are flagged.
- **`campaigns.py`** moves content `draft → scheduled → live` on blog, X, LinkedIn, social or email. Publishing counts against Marketing's caps. Ad budgets above `AD_AUTO_APPROVE_USD` wait for `approve_ads(password)` and count against weekly and monthly ad spend.
- **`retention.py`** scores each account's churn risk from 0 to 100 (days inactive, usage, tickets, plan, MRR).
  - Risk 60+: sends a **Check-in**.
  - Healthy monthly accounts with heavy use: sent an **Upsell**.
  - Cancelled accounts: sent **Win-back** emails on days 1, 7 and 21.
  - **Save offer:** sent when Support passes on a cancellation request.
  - Discounts above `DISCOUNT_MAX_AUTO_PCT` wait for your password.
- **`watchdog.py`** alerts you about limits hit (and warns at 80%), overdue invoices, pending sweeps, ad budgets, refunds and discounts, late first replies, and deals stuck in negotiation. The same alert is not repeated within 6 hours. The morning briefing covers money, sales, support, marketing and retention, plus what needs you.

### Templates (`office/library.py`, `data/templates/<agent>/<folder>/<name>.json`)
| Agent | Folders | Key fields |
|---|---|---|
| product_builder | Chrome Extensions · Add-Ons · Azure Enterprise SaaS & Billing | `goal`, `outline` |
| customer_finder | Lead search playbooks | `goal`, `outline` |
| closer | Reach-outs | `channel`, `when` (First touch / Follow-up / Offer / close / Breakup), `subject`, `body` |
| ledger | Invoices & billing | `title`, `lines`, `terms`, `reminders_days` |
| marketing | Content & SEO · Social · Ads & launches | `goal`, `outline` |
| retention | Win-back · Upsell | `when` (Check-in / Save offer / Win-back 1-3 / Upsell), `discount_pct`, `subject`, `body` |
| support | Macros | `when` (Acknowledge / Answer / Resolve / Save offer), `tags` (howto, bug, billing, refund, cancel, other), `subject`, `body` |

In outlines, each 2 spaces of indent is one level deeper. Placeholders like `{first_name}`, `{business}`, `{amount}`, `{discount}` and `{help_link}` are filled in automatically. Add a folder or file and the agent picks it up; no code change is needed.

### Adapters (`office/adapters.py`)
This is the only code that touches the outside world. Each piece has a dry-run version: `DryRunWallet`, `DryRunOutbound` (email/SMS), `StubSearch`, `DryRunPublisher`, `DryRunAds`, `DryRunPayments` (refunds) and `DryRunNotifier` (alerts to you). Everything they "do" is written to `outbox` in `data/state.json`, so you can read a whole night's work in the morning.

### State
Everything is kept in one file, `data/state.json`. You can swap `store.py` for a database later without touching the rest.

---

## 5b. Plugins & new agents — see PLUGINS.md

- **New agent, no code:** drop a JSON file in `python/agents.d/`.
- **New tool, hook or integration:** drop a folder with `plugin.json` in `python/plugins/`. It can be written in Python, as any command-line program (Node, Go, Rust, bash…) or as a web address.
- **Plugins can react to 18 events,** such as `deal.won`, `invoice.paid`, `ticket.escalated` and `limit.hit`.
- **Real integrations are swappable plugins:** wallet, payments, ads, email, publishing, search, alerts. Pick them in `.env` with `ADAPTER_*`.
- **Permissions:** each plugin declares what it's allowed to do. Plugins that can bill, spend or move money need your password to enable.
- **Commands:** `python run.py plugin-new <id> --lang python|node|http|bash` · `plugins` · `plugin-enable <id>` · `agents` · `tools` · `events`

---

## 6. API (for wiring the HTML)

Interactive docs at `http://127.0.0.1:8000/docs`. Password-protected calls take `{"password": "..."}`.

**Everything:** `GET /api/state`, `POST /api/tick`
**Agents:** `POST /api/agents/{key}/run` `{"text"}` · `POST /api/agents/{key}/goal` `{"goal","outline"}`
**Limits:** `POST /api/limits/{key}/cap` `{"kind","cap","password"}` · `POST /api/limits/{key}/bypass?hours=24` · `POST /api/limits/{key}/end-bypass`
**Ledger:** `POST /api/ledger/sweep` · `/sweep/approve` · `/sweep/hold` · `POST /api/ledger/invoices/{id}/paid`
**Closer:** `POST /api/closer/step` · `POST /api/closer/deals/{id}/reply` `{"text","signed"}` · `PUT /api/closer/instructions` · `PUT /api/closer/auto` `{"on"}`
**Support:** `POST /api/support/tickets` · `/support/step` · `/tickets/{id}/customer-reply` · `/tickets/{id}/reply` · `/tickets/{id}/resolve?rating=5` · `/tickets/{id}/approve-refund` · `PUT /api/support/instructions` · `PUT /api/support/auto`
**Campaigns:** `POST /api/campaigns` · `/campaigns/{id}/schedule` `{"text": ISO date}` · `/{id}/publish` · `/publish-due` · `/{id}/ads` `{"budget_usd","targeting"}` · `/{id}/ads/approve` · `/{id}/ads/reject` · `PUT /api/campaigns/auto-publish`
**Retention:** `POST /api/retention/accounts` · `GET /api/retention/at-risk` · `POST /api/retention/accounts/{id}/cancelled` · `/retention/step` · `/retention/actions/{id}/approve`
**Watchdog:** `POST /api/watchdog/check` · `GET /api/watchdog/briefing`
**Plugins:** `GET /api/plugins` · `POST /api/plugins/{id}/enable` `{"password"}` · `/disable` · `/reload` · `GET /api/agents` · `GET /api/tools` · `GET /api/events`
**Templates:** `GET/POST /api/templates` · `GET/DELETE /api/templates/{path}` · `POST /api/templates/{path}/load`

---

## 7. Letting OpenAI models work on this

- Point Codex (or any GPT coding agent) at this folder. It reads **`AGENTS.md`** first: the map of the code, the rules, and how to test.
- For UI work, give it `spec/ui-spec.json` and the HTML files.
- Example asks:
  - "Wire the Support desk panel in The Lobby.html to /api/support."
  - "Add a Stripe refund adapter."
  - "Add a Telegram notifier for Watchdog alerts."

---

## 8. Going live (checklist)

1. Keep `DRY_RUN=1`. Run `python run.py seed`, then `python run.py night` for a few nights, and read `outbox` in `data/state.json`.
2. Replace adapters one at a time: search → email/SMS → publisher → ads → refunds → notifier → **wallet last**.
3. Follow anti-spam and privacy law (CAN-SPAM, GDPR, TCPA): a real sender, an opt-out, and consent before texting.
4. Start with low auto-approve amounts (`SWEEP_AUTO_APPROVE_USD`, `AD_AUTO_APPROVE_USD`, `REFUND_AUTO_USD`, `DISCOUNT_MAX_AUTO_PCT`).
5. Set a strong owner password. Never commit `.env` or `data/owner.json` (`.gitignore` covers both).
6. Update `PRICES` in `config.py` for the models you use.

Payments, refunds, tax and outreach rules vary by country. Check with an accountant before agents invoice or refund real customers.
