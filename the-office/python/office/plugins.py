"""Plugin system — drop a folder with a plugin.json into python/plugins/ and it's loaded on start.

A plugin can add, in any combination:
  tools     functions agents can call      (Python, any command-line program, or an HTTP endpoint)
  events    reactions to things happening   (same three kinds)
  agents    new agents as JSON/YAML files   (plugins/<id>/agents/*.json)
  templates new template folders            (plugins/<id>/templates/<agent>/<folder>/*.json)
  adapters  real integrations               (wallet, payments, ads, outbound, publisher, search, notifier)

Every plugin declares permissions. The API it gets can only do what those permissions allow, and limits,
passwords and approval gates still apply. See PLUGINS.md for the full guide."""
import importlib.util
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from . import config, events, problems, store
from .security import require as require_password

PERMISSIONS = {
    "read_state": "Read a snapshot of agents, money and queues",
    "files": "Write files inside an agent workspace",
    "leads": "Save leads for the Closer",
    "send_messages": "Send email/SMS/chat, open tickets, create campaigns",
    "notify": "Send alerts to the owner",
    "billing": "Create invoices and request sweeps (sweeps still need approval above the limit)",
    "spend": "Charge dollars against agents' spend limits",
    "network": "Call external URLs",
    "move_money": "Provide a wallet / payments / ads adapter",
}
SENSITIVE = {"move_money", "spend", "billing"}           # enabling needs the owner password
ADAPTER_KINDS = {"wallet": "move_money", "payments": "move_money", "ads": "move_money",
                 "outbound": "send_messages", "publisher": "send_messages", "search": "network", "notifier": "notify"}
LIVE_ONLY = {"wallet", "payments", "ads", "outbound", "publisher"}   # ignored while DRY_RUN=1


class PluginError(RuntimeError):
    pass


def _expand(v):
    if isinstance(v, str):
        return os.path.expandvars(v)
    if isinstance(v, dict):
        return {k: _expand(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_expand(x) for x in v]
    return v


class CommandHandler:
    """Runs any program. Sends one JSON message on stdin, reads one JSON object from stdout.
    Use "{python}" in the command to mean the current Python interpreter."""
    def __init__(self, plugin, spec):
        self.plugin, self.spec = plugin, spec

    def __call__(self, message: dict) -> dict:
        cmd = [sys.executable if c == "{python}" else _expand(c) for c in self.spec["command"]]
        env = {**os.environ, "OFFICE_PLUGIN_ID": self.plugin.id, **{k: str(v) for k, v in _expand(self.spec.get("env", {})).items()}}
        try:
            r = subprocess.run(cmd, input=json.dumps(message, default=str), capture_output=True, text=True,
                               cwd=self.plugin.path, env=env, timeout=self.spec.get("timeout", 30))
        except FileNotFoundError:
            raise PluginError(f"{self.plugin.id}: command not found: {cmd[0]}")
        except subprocess.TimeoutExpired:
            raise PluginError(f"{self.plugin.id}: command timed out")
        if r.returncode != 0:
            raise PluginError(f"{self.plugin.id}: exit {r.returncode}: {r.stderr.strip()[-500:]}")
        out = r.stdout.strip()
        try:
            return json.loads(out.splitlines()[-1]) if out else {}
        except json.JSONDecodeError:
            raise PluginError(f"{self.plugin.id}: stdout was not JSON: {out[-300:]}")


class HttpHandler:
    """POSTs the JSON message to a URL and reads a JSON reply. Works with Zapier, Make, n8n, Lambda, any server."""
    def __init__(self, plugin, spec):
        self.plugin, self.spec = plugin, spec

    def __call__(self, message: dict) -> dict:
        url = _expand(self.spec["url"])
        if not url.startswith(("http://", "https://")):
            raise PluginError(f"{self.plugin.id}: url not set ({self.spec['url']})")
        headers = {"Content-Type": "application/json", "X-Office-Plugin": self.plugin.id, **_expand(self.spec.get("headers", {}))}
        req = urllib.request.Request(url, data=json.dumps(message, default=str).encode(), headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=self.spec.get("timeout", 15)) as resp:
            body = resp.read().decode() or "{}"
        try:
            return json.loads(body)
        except json.JSONDecodeError:
            return {"result": body}


class Plugin:
    def __init__(self, path: Path, manifest: dict):
        self.path, self.m = path, manifest
        self.id = manifest["id"]
        self.name = manifest.get("name", self.id)
        self.permissions = set(manifest.get("permissions", []))
        unknown = self.permissions - set(PERMISSIONS)
        if unknown:
            raise PluginError(f"{self.id}: unknown permissions {sorted(unknown)}")
        self.errors: list = []
        self.provides: dict = {"tools": [], "events": [], "agents": [], "adapters": [], "templates": False}

    def require(self, perm: str) -> None:
        if perm not in self.permissions:
            raise PermissionError(f"plugin '{self.id}' lacks permission '{perm}'")

    def module(self, name: str):
        key = f"office_plugin_{self.id.replace('-', '_')}_{name.replace('.', '_')}"
        if key in sys.modules:
            return sys.modules[key]
        file = self.path / (name.replace(".", "/") + ".py")
        spec = importlib.util.spec_from_file_location(key, file)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        sys.path.insert(0, str(self.path))
        try:
            spec.loader.exec_module(mod)
        finally:
            sys.path.remove(str(self.path))
        return mod

    def resolve(self, spec):
        """'python:module:attr' | {"command": [...]} | {"url": "..."}"""
        if isinstance(spec, str) and spec.startswith("python:"):
            _, mod, attr = spec.split(":", 2)
            return getattr(self.module(mod), attr)
        if isinstance(spec, dict) and "command" in spec:
            return CommandHandler(self, spec)
        if isinstance(spec, dict) and "url" in spec:
            self.require("network")
            return HttpHandler(self, spec)
        raise PluginError(f"{self.id}: bad handler {spec!r}")


class PluginAPI:
    """What a plugin is allowed to do. Every method checks the plugin's permissions."""
    def __init__(self, plugin: Plugin, hub, agent: str | None = None):
        self.plugin, self.hub, self.agent = plugin, hub, agent

    def _p(self, perm):
        self.plugin.require(perm)

    def state(self) -> dict:
        self._p("read_state"); return self.hub.snapshot()

    def send_message(self, channel: str, to: str, subject: str, body: str) -> str:
        self._p("send_messages"); return self.hub.outbound.send(channel, to, subject, body)

    def notify_owner(self, text: str) -> None:
        self._p("notify"); self.hub.watchdog.notifier.notify(f"[{self.plugin.id}] {text}")

    def save_lead(self, name, contact, email="", channel="Email", value=0.0, score=0, **extra):
        self._p("leads"); return self.hub.closer.add_lead(name, contact, email, channel, value, score, **extra)

    def update_lead(self, deal_id, **fields):
        self._p("leads"); return self.hub.closer.update_lead(deal_id, **fields)

    def leads(self):
        self._p("leads"); return self.hub.closer.snapshot()

    def open_ticket(self, customer, contact, text, email="", channel="Email", subject="", mrr=0.0):
        self._p("send_messages"); return self.hub.desk.open_ticket(customer, contact, text, email, channel, subject, mrr)

    def create_campaign(self, name, channel, title, body, audience=0, scheduled_for=None):
        self._p("send_messages"); return self.hub.campaigns.create(name, channel, title, body, f"plugin:{self.plugin.id}", audience, scheduled_for)

    def create_invoice(self, client, amount, email=""):
        self._p("billing"); return self.hub.ledger.create_invoice(client, amount, f"plugin:{self.plugin.id}", email=email)

    def request_sweep(self):
        self._p("billing"); return self.hub.ledger.request_sweep()

    def charge(self, agent: str, usd: float) -> None:
        self._p("spend")
        from .limits import LimitGuard
        LimitGuard(agent).charge_usd(usd)

    def write_file(self, agent: str, path: str, content: str) -> str:
        self._p("files")
        from .tools import Ctx, _safe
        p = _safe(Ctx(agent=agent), path)
        p.parent.mkdir(parents=True, exist_ok=True)
        # Explicit utf-8: the platform default is cp1252 on Windows, which corrupts any
        # non-ASCII character an agent writes into a file the user later downloads.
        p.write_text(content, encoding="utf-8")
        return str(p)

    def emit(self, name: str, payload: dict | None = None) -> None:
        events.emit(f"plugin.{self.plugin.id}.{name}", payload or {})

    def log(self, msg: str) -> None:
        store.put("plugin_log", (store.get("plugin_log", []) + [{"t": time.strftime("%H:%M:%S"), "plugin": self.plugin.id, "msg": msg}])[-500:])

    REQUESTS = {"send_message", "notify_owner", "save_lead", "update_lead", "open_ticket", "create_campaign", "create_invoice",
                "request_sweep", "charge", "write_file", "emit", "log"}

    def run_requests(self, reqs: list) -> list:
        """External plugins ask for actions by returning {"requests": [{"type": "notify_owner", "text": "..."}]}."""
        out = []
        for r in reqs or []:
            r = dict(r)
            kind = r.pop("type", "")
            if kind not in self.REQUESTS:
                out.append({"type": kind, "error": "unknown request type"})
                continue
            try:
                out.append({"type": kind, "result": getattr(self, kind)(**r)})
            except Exception as e:
                out.append({"type": kind, "error": f"{type(e).__name__}: {e}"})
        return out


class PluginManager:
    def __init__(self):
        self.plugins: dict = {}
        self.adapters: dict = {}
        self.hub = None
        self.loaded = False

    # ---- enable / disable
    def _enabled_map(self) -> dict:
        return store.get("plugins", {}).get("enabled", {})

    def is_enabled(self, p: Plugin) -> bool:
        return self._enabled_map().get(p.id, p.m.get("enabled", True))

    def set_enabled(self, plugin_id: str, on: bool, password: str | None = None) -> None:
        p = self.discover().get(plugin_id)
        if not p:
            raise KeyError(plugin_id)
        if on and (p.permissions & SENSITIVE):
            require_password(password or "")
        st = store.get("plugins", {"enabled": {}})
        st.setdefault("enabled", {})[plugin_id] = on
        store.put("plugins", st)
        self.load(self.hub, force=True)

    # ---- discovery & loading
    def discover(self) -> dict:
        found = {}
        if config.PLUGINS_DIR.exists():
            for mf in sorted(config.PLUGINS_DIR.glob("*/plugin.json")):
                try:
                    p = Plugin(mf.parent, json.loads(mf.read_text(encoding="utf-8")))
                    found[p.id] = p
                except Exception as e:
                    problems.record("plugin", mf.parent.name, e, detail=str(mf))
        return found

    def load(self, hub=None, force: bool = False):
        if hub is not None:
            self.hub = hub
        if self.loaded and not force:
            return self
        from . import agents, library, tools
        events.clear()
        problems.clear()
        for name in [n for n, t in tools.TOOLS.items() if t.get("plugin")]:
            del tools.TOOLS[name]
        agents.reset_external()
        library.EXTRA_ROOTS.clear()
        self.adapters = {}
        self.plugins = self.discover()
        for p in self.plugins.values():
            if self.is_enabled(p):
                try:
                    self._activate(p, agents, library, tools)
                except Exception as e:
                    p.errors.append(f"{type(e).__name__}: {e}")
                    problems.record("plugin", p.id, e, detail="activation failed")
        if config.AGENTS_DIR.exists():
            for f in sorted(config.AGENTS_DIR.glob("*")):
                if f.suffix in (".json", ".yaml", ".yml"):
                    try:
                        agents.register_from_file(f, source="agents.d")
                    except Exception as e:
                        problems.record("agents.d", f.stem, e, detail=str(f.name))
        self.loaded = True
        return self

    def _activate(self, p: Plugin, agents, library, tools) -> None:
        for t in p.m.get("tools", []):
            self._register_tool(p, tools, t, p.resolve(t["handler"]))
        for modname in p.m.get("python", []):
            # A declared module that is missing must be reported, not raised and
            # swallowed: plugin.json keeps listing research.py after the file is
            # deleted, and the plugin would otherwise just lose its tools quietly.
            declared = p.path / (modname.replace(".", "/") + ".py")
            if not declared.exists():
                problems.record(
                    "plugin", p.id,
                    f"declared python module '{modname}' is missing",
                    detail=f"expected {declared.name} in {p.id}",
                )
                continue
            mod = p.module(modname)
            for obj in vars(mod).values():
                if callable(obj) and hasattr(obj, "_office_tool"):
                    self._register_tool(p, tools, obj._office_tool, obj)
                for ev in getattr(obj, "_office_events", []) if callable(obj) else []:
                    self._register_event(p, ev, obj)
        for e in p.m.get("events", []):
            self._register_event(p, e["on"], p.resolve(e["handler"]))
        for kind, spec in p.m.get("adapters", {}).items():
            if kind not in ADAPTER_KINDS:
                raise PluginError(f"unknown adapter kind '{kind}'")
            p.require(ADAPTER_KINDS[kind])
            self.adapters.setdefault(kind, {})[p.id] = (p, spec)
            p.provides["adapters"].append(kind)
        for f in sorted((p.path / "agents").glob("*")) if (p.path / "agents").exists() else []:
            if f.suffix in (".json", ".yaml", ".yml"):
                p.provides["agents"].append(agents.register_from_file(f, source=p.id).key)
        if (p.path / "templates").exists():
            library.EXTRA_ROOTS.append(p.path / "templates")
            p.provides["templates"] = True

    def _register_tool(self, p, tools, t, handler) -> None:
        name = t["name"]
        if name in tools.TOOLS and not tools.TOOLS[name].get("plugin"):
            raise PluginError(f"tool '{name}' already exists in core")
        params = dict(t.get("parameters") or {"type": "object", "properties": {}, "required": []})
        params.setdefault("type", "object")
        params.setdefault("properties", {})
        params.setdefault("required", list(params["properties"]))
        params["additionalProperties"] = False
        strict = set(params["required"]) == set(params["properties"])
        is_python = not isinstance(handler, (CommandHandler, HttpHandler))

        def fn(ctx, **args):
            g = ctx.guard
            if t.get("counts_as") and g and t["counts_as"] in g.snapshot()["meters"]:
                g.use(t["counts_as"])
            if t.get("cost_usd") and g:
                g.charge_usd(float(t["cost_usd"]))
            api = PluginAPI(p, ctx.hub or self.hub, ctx.agent)
            if is_python:
                return handler(args, api)
            out = handler({"type": "tool", "tool": name, "args": args, "agent": ctx.agent})
            done = api.run_requests(out.get("requests"))
            if out.get("error"):
                raise PluginError(out["error"])
            res = out.get("result", out)
            return {"result": res, "requests": done} if done else res

        tools.TOOLS[name] = {"fn": fn, "plugin": p.id, "agents": list(t.get("agents") or []), "schema": {
            "type": "function", "name": name, "description": t.get("description", ""), "parameters": params, "strict": strict}}
        p.provides["tools"].append(name)

    def _register_event(self, p, pattern, handler) -> None:
        is_python = not isinstance(handler, (CommandHandler, HttpHandler))

        def fn(event, payload):
            api = PluginAPI(p, self.hub)
            if is_python:
                return handler(payload, api) if handler.__code__.co_argcount <= 2 else handler(event, payload, api)
            out = handler({"type": "event", "event": event, "payload": payload})
            api.run_requests((out or {}).get("requests"))

        events.on(pattern, fn, source=p.id)
        p.provides["events"].append(pattern)

    # ---- adapters
    def get_adapter(self, kind: str, default):
        choice = os.getenv(f"ADAPTER_{kind.upper()}", "").strip()
        if not choice:
            return default
        if config.DRY_RUN and kind in LIVE_ONLY:
            print(f"[plugins] DRY_RUN=1 → using dry-run {kind} (ADAPTER_{kind.upper()}={choice} ignored)")
            return default
        hit = self.adapters.get(kind, {}).get(choice)
        if not hit:
            print(f"[plugins] adapter '{choice}' for {kind} not found or plugin disabled — using default")
            return default
        p, spec = hit
        cls = p.resolve(spec)
        return cls() if isinstance(cls, type) else cls

    # ---- info
    def info(self) -> list:
        self.load(self.hub)
        return [{"id": p.id, "name": p.name, "version": p.m.get("version", "0"), "description": p.m.get("description", ""),
                 "enabled": self.is_enabled(p), "permissions": sorted(p.permissions), "provides": p.provides, "errors": p.errors,
                 "path": str(p.path)} for p in self.plugins.values()]


manager = PluginManager()

# ---------------------------------------------------------------- scaffolding
SCAFFOLD = {
    "python": {
        "plugin.json": {"id": "{id}", "name": "{id}", "version": "0.1.0", "description": "Describe what this plugin does.",
                        "permissions": ["notify"], "python": ["main"]},
        "main.py": '"""{id} — a Python plugin for The Office."""\nfrom office.sdk import on, tool\n\n\n'
                   '@tool("{tool}", "Describe the tool for the model.", {"text": {"type": "string"}})\n'
                   'def {tool}(args, api):\n    return {"echo": args["text"]}\n\n\n'
                   '@on("deal.won")\ndef on_deal_won(payload, api):\n    api.notify_owner("Deal won: " + payload.get("name", "?"))\n',
    },
    "node": {
        "plugin.json": {"id": "{id}", "name": "{id}", "version": "0.1.0", "description": "A Node.js plugin.",
                        "permissions": ["notify"],
                        "tools": [{"name": "{tool}", "description": "Describe the tool for the model.",
                                   "parameters": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
                                   "handler": {"command": ["node", "index.js"], "timeout": 20}}],
                        "events": [{"on": "deal.won", "handler": {"command": ["node", "index.js"]}}]},
        "index.js": "// Reads one JSON message on stdin, writes one JSON object to stdout.\n"
                    "let raw = '';\nprocess.stdin.on('data', c => raw += c);\nprocess.stdin.on('end', () => {\n"
                    "  const msg = JSON.parse(raw || '{}');\n"
                    "  if (msg.type === 'tool') {\n    console.log(JSON.stringify({ result: { echo: msg.args.text } }));\n"
                    "  } else if (msg.type === 'event') {\n"
                    "    console.log(JSON.stringify({ requests: [{ type: 'notify_owner', text: 'Deal won: ' + (msg.payload.name || '?') }] }));\n"
                    "  } else console.log('{}');\n});\n",
    },
    "http": {
        "plugin.json": {"id": "{id}", "name": "{id}", "version": "0.1.0", "description": "Forwards events to a webhook (Zapier, Make, n8n, your server).",
                        "enabled": False, "permissions": ["network"],
                        "events": [{"on": "*", "handler": {"url": "$WEBHOOK_URL", "headers": {"Authorization": "Bearer $WEBHOOK_TOKEN"}}}]},
    },
    "bash": {
        "plugin.json": {"id": "{id}", "name": "{id}", "version": "0.1.0", "description": "A shell-script plugin.",
                        "permissions": [],
                        "tools": [{"name": "{tool}", "description": "Disk usage of the agent workspace.",
                                   "parameters": {"type": "object", "properties": {}, "required": []},
                                   "handler": {"command": ["bash", "tool.sh"]}}]},
        "tool.sh": '#!/usr/bin/env bash\n# stdin: {"type":"tool",...}   stdout: one JSON object\nread -r _msg\n'
                   'echo "{\\"result\\": {\\"disk\\": \\"$(du -sh . | cut -f1)\\"}}"\n',
    },
}


def scaffold(plugin_id: str, lang: str = "python") -> Path:
    if lang not in SCAFFOLD:
        raise ValueError(f"lang must be one of {sorted(SCAFFOLD)}")
    d = config.PLUGINS_DIR / plugin_id
    if d.exists():
        raise FileExistsError(d)
    d.mkdir(parents=True)
    tool_name = plugin_id.replace("-", "_") + "_tool"
    for fname, content in SCAFFOLD[lang].items():
        text = json.dumps(content, indent=2) if isinstance(content, dict) else content
        (d / fname).write_text(text.replace("{id}", plugin_id).replace("{tool}", tool_name))
    return d
