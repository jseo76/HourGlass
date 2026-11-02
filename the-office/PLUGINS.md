# Plugins, new agents and other languages

You can extend The Office without editing the core:

| You want to… | Do this | Code needed? |
|---|---|---|
| Add an agent | Drop a JSON/YAML file in `python/agents.d/` | No |
| Add a tool, hook or integration | Drop a folder with `plugin.json` in `python/plugins/` | A little, in **any language** |
| Connect Zapier / Make / n8n | Enable `webhook-forwarder`, set `WEBHOOK_URL` | No |
| Use real email / alerts | Enable `smtp-email` / `telegram-alerts`, set `ADAPTER_*` in `.env` | No |

```
python run.py plugin-new my-plugin --lang python   # or node | http | bash
python run.py plugins                              # what's loaded, permissions, errors
python run.py plugin-enable my-plugin
python run.py agents                               # every agent + any missing tools
python run.py tools                                # every tool + which plugin adds it
python run.py events                               # event list + recent deliveries
```

API equivalents: `GET /api/plugins`, `POST /api/plugins/{id}/enable` `{"password": ...}`, `/disable`, `/reload`, `GET /api/agents`, `GET /api/tools`, `GET /api/events`.

---

## 1. New agent, no code (`agents.d/`)

```json
{
  "key": "pricing_analyst",
  "name": "Pricing Analyst",
  "room": "office",
  "role": "Research competitor pricing and recommend price points.",
  "model": "gpt-4.1",
  "tools": ["search_web", "write_file", "complete_step"],
  "instructions": "Show sources for every price.",
  "limits": { "searches_day": {"cap": 100, "period": "day"}, "spend_week": {"cap": 10, "period": "week"} }
}
```
- `tools` can list any core tool or plugin tool (run `python run.py tools` to see them).
- `limits` gives the agent its own caps. Changing or bypassing them needs your password, same as built-in agents.
- Run it: `python run.py ask pricing_analyst "Price check for knowledge-capture apps"`.
- To bundle an agent with a plugin, put the same file in `plugins/<id>/agents/` instead.

---

## 2. Plugin anatomy

```
plugins/my-plugin/
├── plugin.json        ← required
├── main.py            ← Python code (optional)
├── index.js / tool.sh ← code in any language (optional)
├── agents/*.json      ← agents this plugin adds (optional)
└── templates/<agent>/<folder>/*.json   ← templates this plugin adds (optional)
```

```json
{
  "id": "my-plugin",
  "name": "My plugin",
  "version": "1.0.0",
  "description": "What it does",
  "enabled": true,
  "permissions": ["notify", "files"],
  "python": ["main"],
  "tools":   [{ "name": "...", "description": "...", "parameters": { JSON Schema }, "handler": HANDLER,
                "counts_as": "searches_day", "cost_usd": 0.01 }],
  "events":  [{ "on": "deal.won", "handler": HANDLER }],
  "adapters": { "outbound": "python:module:ClassName" }
}
```

**HANDLER** can be any of three kinds:
- `"python:module:function"`: a Python function in the plugin folder.
- `{"command": ["node", "index.js"], "timeout": 20, "env": {...}}`: **any program** (Node, Go, Rust, Ruby, C#, bash…). Use `"{python}"` to mean the current Python.
- `{"url": "https://…", "headers": {...}}`: **any HTTP endpoint**. `$ENV_VARS` are expanded. Needs the `network` permission.

**Tool options:**
- `counts_as` charges one unit of that limit (e.g. `searches_day`) each time a limited agent calls the tool.
- `cost_usd` charges the agent's spend caps on each call.

---

## 3. Writing tools and hooks

### Python
```python
from office.sdk import tool, on

@tool("word_count", "Count words in a text", {"text": {"type": "string"}})
def word_count(args, api):
    return {"words": len(args["text"].split())}

@on("deal.won", "invoice.paid")
def celebrate(payload, api):
    api.notify_owner(f"{payload.get('name') or payload.get('client')} 🎉")
```
List the module in `"python": ["main"]`.

### Any other language (stdin → stdout JSON)
Your program gets **one JSON message on stdin**:
```json
{"type": "tool",  "tool": "enrich_company", "args": {"name": "Keystone Aerospace"}, "agent": "customer_finder"}
{"type": "event", "event": "lead.added", "payload": { ...lead... }}
```
It prints **one JSON object on stdout**:
```json
{"result": {"category": "manufacturing"},
 "requests": [{"type": "notify_owner", "text": "Big lead!"}]}
```
or `{"error": "what went wrong"}`. A non-zero exit code also counts as an error. HTTP handlers use the same request and reply bodies.

Go example:
```go
package main
import ("encoding/json"; "os")
func main() {
  var m map[string]any; json.NewDecoder(os.Stdin).Decode(&m)
  json.NewEncoder(os.Stdout).Encode(map[string]any{"result": "hello from Go"})
}
```
`"handler": {"command": ["go", "run", "main.go"]}` (or point to a compiled binary).

---

## 4. Permissions & the plugin API

A plugin can only do what its `permissions` allow. Python handlers get `api`; other languages ask for actions through `requests`.

| Permission | API method / request type |
|---|---|
| `read_state` | `api.state()` |
| `files` | `api.write_file(agent, path, content)`: only inside that agent's workspace |
| `leads` | `api.save_lead(name, contact, email, channel, value, score)` |
| `send_messages` | `api.send_message(channel, to, subject, body)`, `api.open_ticket(...)`, `api.create_campaign(...)` |
| `notify` | `api.notify_owner(text)` |
| `billing` | `api.create_invoice(client, amount, email)`, `api.request_sweep()` (big sweeps still wait for you) |
| `spend` | `api.charge(agent, usd)`: counts against that agent's caps |
| `network` | allows `url` handlers and the `search` adapter |
| `move_money` | allows `wallet`, `payments` and `ads` adapters |

Always available: `api.emit(name, payload)` (sent as `plugin.<id>.<name>`) and `api.log(msg)`.

**Safety rules built into the core:**
- Enabling a plugin with `billing`, `spend` or `move_money` needs the **owner password**.
- Plugins can't skip limits, approvals or passwords. Sweeps, refunds over the limit, big ad budgets and big discounts still wait for you.
- While `DRY_RUN=1`, plugin adapters for wallet, payments, ads, outbound and publisher are ignored. Search and notifier still work.
- A crashing plugin is logged (`python run.py plugins` and `events`) and never stops the other agents.

---

## 5. Events

| Event | When |
|---|---|
| `lead.added` | Customer Finder saved a 70+ lead |
| `deal.updated` / `deal.replied` / `deal.won` | Closer pipeline |
| `invoice.created` / `invoice.paid` | Ledger |
| `sweep.pending` / `sweep.executed` | Treasury sweeps |
| `ticket.opened` / `ticket.updated` / `ticket.escalated` / `ticket.resolved` | Support |
| `campaign.published` / `ads.pending` / `ads.live` | Marketing |
| `retention.action` | Check-in, save, win-back or upsell sent or queued |
| `limit.hit` | Any agent hit a cap |
| `alert` | Watchdog alert |
| `plugin.<id>.<name>` | Custom events from plugins |

You can subscribe to an exact name, a prefix (`"deal.*"`) or everything (`"*"`). Events are delivered after the action that caused them has finished saving: at the end of each `tick`, each API call and each agent run.

---

## 6. Adapters (real integrations)

| Kind | Used by | Needs |
|---|---|---|
| `outbound` | Closer, Support, Retention, plugins | `send_messages` |
| `publisher` | Campaigns | `send_messages` |
| `ads` | Campaigns | `move_money` |
| `payments` | Support refunds | `move_money` |
| `wallet` | Ledger sweeps | `move_money` |
| `search` | `search_web` tool | `network` |
| `notifier` | Watchdog alerts and briefing | `notify` |

Point to a class in `plugin.json` (`"adapters": {"outbound": "python:smtp:SmtpOutbound"}`), then choose it in `.env` with `ADAPTER_OUTBOUND=smtp-email`. The class needs the same method as the dry-run version in `office/adapters.py`, for example `send(channel, to, subject, body)` or `notify(text)`.

---

## 7. Included examples

| Plugin | On by default | Shows |
|---|---|---|
| `hello-python` | yes | Python tools, `deal.won` and `limit.hit` hooks, a new **Content Reviewer** agent, a template folder |
| `webhook-forwarder` | no | Every event sent to Zapier, Make, n8n or your server |
| `smtp-email` | no | A real email adapter |
| `telegram-alerts` | no | Owner alerts and the morning briefing on your phone |
| `opportunity-lab` | yes | **Opportunity Scout**: researches Chrome extensions, Workspace add-ons, Microsoft 365 apps and SaaS, and writes evidence-backed $10k/month reports for Coder to build |
| `agents.d/pricing-analyst.json` | n/a | An agent with no code, with its own limits |
