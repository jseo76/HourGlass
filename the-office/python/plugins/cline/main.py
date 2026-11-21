"""Cline plugin: makes Cline the autonomous coding brain inside an office.

Cline runs headless in the VM with its real toolset (shell, file edits, tests,
browser). Office agents hand Cline a task and read back the final report.

Safety: this is a plugin, so it stays inside the plugin permission model and
the owner-password / limit / approval gates. It never touches money, and it can
only work inside the calling agent's workspace (permission: files).
"""
import json
import os
import shutil
import subprocess

from office.sdk import on, tool
from office.tools import Ctx, _safe

STATE_DIR = os.getenv("CLINE_STATE_DIR") or os.path.join(os.path.dirname(__file__), ".cline-state")


def _binary() -> str:
    """Find the Cline CLI, preferring an explicit override."""
    override = os.getenv("CLINE_BIN")
    if override:
        return override
    for name in ("cline", "cline.cmd", "cline.exe"):
        found = shutil.which(name)
        if found:
            return found
    return "cline"


def _provider_env() -> dict:
    """Provider connection variables for one Cline run.

    Cline 3.x has no run-level --baseurl (only `cline auth` takes one), so
    relying on a machine-global `cline auth` makes the endpoint invisible to the
    repo: it does not survive a fresh VM, a second resource, or CI. The core
    reads OPENAI_BASE_URL from the environment instead, which is per-run and
    reproducible, so set it here.
    """
    endpoint = os.getenv("FOUNDRY_ENDPOINT") or os.getenv("OPENAI_BASE_URL")
    env = {}
    if endpoint:
        env["OPENAI_BASE_URL"] = endpoint
    api_version = os.getenv("FOUNDRY_API_VERSION")
    if api_version:
        env["OPENAI_API_VERSION"] = api_version
    key = os.getenv("CLINE_API_KEY") or os.getenv("FOUNDRY_API_KEY")
    if key:
        env["OPENAI_API_KEY"] = key
    return env


def _provider_args() -> list:
    """Build the per-run Cline provider flags.

    Provider, model and key are run flags. The base URL is not: it travels in
    the environment via _provider_env(), because `cline run` does not accept it.
    """
    provider = os.getenv("CLINE_PROVIDER", "openai-compatible")
    model = os.getenv("CLINE_MODEL") or os.getenv("MODEL_PRODUCT_BUILDER") or os.getenv("OFFICE_MODEL")
    key = os.getenv("CLINE_API_KEY") or os.getenv("FOUNDRY_API_KEY")
    args = ["-P", provider]
    if model:
        args += ["-m", model]
    if key:
        args += ["-k", key]
    return args


def _workspace_dir(agent: str, cwd: str | None) -> str:
    """Resolve a cwd inside the calling agent's workspace, or fall back to its root."""
    ctx = Ctx(agent=agent)
    root = _safe(ctx, ".")
    if not cwd:
        return str(root)
    try:
        return str(_safe(ctx, cwd))
    except Exception:
        return str(root)


@tool(
    "cline_run",
    "Hand a coding task to Cline, the autonomous coding brain. Cline works in the VM with shell, "
    "file edits, tests and a browser, then returns a final report. Use for building Chrome "
    "extensions, Workspace add-ons, websites, scripts and any repo work.",
    {
        "task": {"type": "string", "description": "What Cline should build or fix."},
        "cwd": {"type": "string", "description": "Working directory inside your workspace (optional)."},
        "plan_only": {"type": "boolean", "description": "Plan first; make no changes."},
        "timeout_seconds": {"type": "integer", "description": "Give up after this many seconds (default 900)."},
    },
    required=["task"],
    counts_as="queries_day",
    agents=["product_builder", "marketing"],
)
def cline_run(args, api):
    task = (args.get("task") or "").strip()
    if not task:
        return {"ok": False, "error": "empty task"}

    agent = api.agent or "product_builder"
    cwd = _workspace_dir(agent, args.get("cwd"))
    os.makedirs(cwd, exist_ok=True)

    timeout = int(args.get("timeout_seconds") or os.getenv("CLINE_TIMEOUT", "900"))
    argv = [_binary(), "--json", "-c", cwd]
    if args.get("plan_only"):
        argv += ["-p", "--auto-approve", "false"]
    else:
        argv += ["--auto-approve", "true"]
    argv += _provider_args()
    argv += [task]

    env = {**os.environ, **_provider_env(), "CLINE_DATA_DIR": STATE_DIR, "NO_COLOR": "1"}
    try:
        proc = subprocess.run(argv, input="", capture_output=True, text=True, timeout=timeout, cwd=cwd, env=env)
    except FileNotFoundError:
        return {"ok": False, "error": "Cline CLI not found. Run: npm install -g cline"}
    except subprocess.TimeoutExpired:
        api.notify_owner(f"Cline timed out after {timeout}s on: {task[:80]}")
        return {"ok": False, "error": f"Cline exceeded {timeout}s"}

    final, events = "", 0
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        events += 1
        if msg.get("type") == "run_result" and msg.get("text"):
            final = msg["text"]

    ok = proc.returncode == 0 and bool(final)
    api.emit("run", {"ok": ok, "task": task[:120], "cwd": cwd, "events": events})
    if not ok:
        api.notify_owner(f"Cline task failed (exit {proc.returncode}): {task[:80]}")
    return {"ok": ok, "cwd": cwd, "events": events, "result": final or (proc.stderr or "")[-1500:]}


@on("limit.hit")
def _note_limit(payload, api):
    """Cline runs charge the agent's caps; surface when one trips."""
    api.log(f"{payload.get('agent')} hit {payload.get('kind')}")