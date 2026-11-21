# Cline plugin — the autonomous coding brain

Cline ([cline.bot](https://cline.bot)) runs **headless in the VM** as each office's autonomous
coding brain. Unlike the built-in `AgentRunner` (a chat + function-tool loop), Cline works with a
real toolset — shell, file edits, tests, and a browser — like the VS Code extension, then returns
a final report. Office agents hand it a task and read back the result.

This is how Cline reaches the **open24-7 models on Azure Foundry**, which it cannot see on its own:
we point Cline's OpenAI-compatible provider at the same Foundry deployment the native agents use.

## What it adds

| Kind | Name | Notes |
|---|---|---|
| Tool | `cline_run` | Runs Cline headless. Offered to `product_builder` and `marketing`. |
| Agent | `cline` | A dedicated brain agent (room `office`) that drives Cline. |
| Event hook | `limit.hit` | Logs when a Cline run trips an agent's cap. |

`cline_run` counts one `queries_day` per call, so it is bounded by the calling agent's limits.
It can only work **inside the calling agent's workspace** (permission: `files`). It never touches
money, and it cannot bypass passwords, limits, or approvals.

## Install (once per VM)

```bash
npm install -g cline        # Node 20+, 22 recommended
python run.py plugin-enable cline
```

Per-office toolchains:

```bash
bash plugins/cline/install-cline.sh product    # Office #1: extensions, add-ons, websites, Etsy
bash plugins/cline/install-cline.sh skincare   # Office #2: skincare sales & distribution
bash plugins/cline/install-cline.sh legal      # Office #3: sell PadLock to firms / non-profits
# Windows:
pwsh plugins/cline/install-cline.ps1 -Profile product
```

## Foundry bridge

Cline reuses the office's Foundry settings unless you override them. In `.env`:

```ini
FOUNDRY_ENDPOINT=https://<resource>.openai.azure.com/openai/v1
FOUNDRY_API_KEY=...
FOUNDRY_API_VERSION=2024-10-21
# Optional overrides:
CLINE_PROVIDER=openai-compatible
CLINE_MODEL=<deployment-name>
CLINE_BASE_URL=            # falls back to FOUNDRY_ENDPOINT
CLINE_API_KEY=             # falls back to FOUNDRY_API_KEY
CLINE_TIMEOUT=900
```

The plugin passes these to Cline as `-P/-m/-b/-k` (and `--azure-api-version`) on every run.

## Notes

- **Spend:** the plugin declares the `spend` permission. Enabling a `spend` plugin needs the owner
  password — that gate is unchanged. `cline_run` itself does not charge dollars; it charges the
  agent's `queries_day` meter.
- **DRY_RUN:** Cline runs real commands in its own sandboxed working directory. Keep `DRY_RUN=1`
  for the money/outbound adapters as usual; Cline only writes inside the agent workspace.
- **The three offices:** the plugin is shared. Each office differs only by its VM toolchain
  (`product` / `skincare` / `legal`), selected by the installer.