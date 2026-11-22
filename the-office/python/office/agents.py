"""Agents: built-in specs, agents from files (agents.d/ and plugins), and the OpenAI runner (Responses API)."""
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from . import config, events, outline, store, tools
from .limits import DEFAULTS as LIMIT_DEFAULTS
from .limits import LimitExceeded, LimitGuard

SAFETY = """Rules you must follow:
- Never move money. Ledger requests sweeps; the owner approves large ones.
- Refunds, ad budgets and discounts above the auto limits wait for the owner. Don't try to work around that.
- Respect usage limits. If a tool says a cap is reached, stop and report.
- Only write files inside your workspace.
- Be truthful in every message and post. No fake urgency, no false claims, no fake reviews."""

# The owner's visual language, taken from the room pages in html/. Products the Coder builds must
# look like they came from the same company, so this is given to the Coder with every task. The
# tokens are the real ones from tools/room_theme.py -- do not invent replacements.
DESIGN = """Visual language for anything you build for a customer. Use it exactly; it is the owner's
established design, not a suggestion. Do not substitute a default framework look.

Surfaces are near-black. Never use white page backgrounds or a centred white card.
  page background  #0a0b0d
  panel            #0f1114
  raised panel     #13161a
  borders/hairlines #262c34
  primary text     #e2e8f0
  secondary text   #8b98a8
  accents          #c9d4e0 (steel) or #3ec6ff (cool blue)

These colours carry meaning and must never be reused for decoration:
  #ff6b6b  error, limit reached, destructive
  #f0b84c  needs approval, warning
  #ffb000  links, pinned or emphasised values
  #5ff3ff  code and file references
  #3ecf8e  live, healthy, confirmed

Type and layout:
- System UI stack or a monospace face for anything numeric or code-like.
- Sentence case for headings. No exclamation marks, no marketing adjectives.
- Compact and dense: hairline dividers instead of boxes, small radii (4-6px), no drop shadows.
- Generous but not airy vertical rhythm; the page should look like an instrument, not a brochure.
- Every button states what it does. No "Submit"; use "Start interview", "Export brief".
- Numbers are monospaced and right-aligned so columns line up.

Tone of any user-facing copy:
- Plain, specific, unhyped. State what the thing does and what the user must supply.
- No promises of outcomes, no urgency, no invented statistics or testimonials.
- If the product cannot do something, say so where the user would look for it.

Deliverables are a self-contained folder with no build step and no network dependency:
  index.html, styles.css, app.js, README.md
Write every file as UTF-8."""


@dataclass
class AgentSpec:
    key: str
    name: str
    room: str
    role: str
    model: str = config.OPENAI_MODEL
    tools: list = field(default_factory=list)
    limited: bool = False        # has a LimitGuard (caps + spend)
    instructions_from: str = ""  # Hub attribute whose .instructions get added to the prompt
    instructions: str = ""       # fixed extra instructions (agents from files)
    source: str = "core"         # core | agents.d | <plugin id>


AGENTS = {
    "product_builder": AgentSpec("product_builder", "Coder", "office",
        "Coder. Build advanced AI and enterprise software from Opportunity Scout reports (list_opportunities -> opportunity_brief): Copilot agents, "
        "Teams/M365 apps, Graph connectors, multi-tenant Entra ID SaaS for Azure Marketplace, RAG with citations, evals, enterprise extensions. "
        "Production-grade, secure, tested code in your workspace. No placeholders. Never websites or social-media tools.",
        tools=["read_document", "write_file", "read_file", "list_files", "complete_step"]),
    # Ledger creates the invoice; coinbase_business makes the checkout that actually pays it.
    # This is the only pair in the office that can take money from a stranger.
    "ledger": AgentSpec("ledger", "Ledger", "office",
        "Accountant. Invoice clients and record payments. Real money moves only through the "
        "Coinbase Business checkout link, never from here.",
        tools=["read_document", "ledger_status", "create_invoice", "request_sweep"]),
}

_CORE = set(AGENTS)


def reset_external() -> None:
    for k in [k for k in AGENTS if k not in _CORE]:
        del AGENTS[k]


def _read(path: Path) -> dict:
    # Explicit utf-8: Path.read_text() uses the platform default (cp1252 on
    # Windows), which splits multi-byte UTF-8 such as the curly quotes in the
    # agent instruction files and fails the whole file.
    text = path.read_text(encoding="utf-8")
    if path.suffix in (".yaml", ".yml"):
        try:
            import yaml
        except ImportError:
            raise RuntimeError("pip install pyyaml to use YAML agent files")
        return yaml.safe_load(text)
    return json.loads(text)


def register_from_file(path: Path, source: str = "agents.d") -> AgentSpec:
    """Agent file format (JSON or YAML):
    {"key": "pricing_analyst", "name": "Pricing Analyst", "room": "office", "role": "...", "model": "gpt-4.1",
     "tools": ["search_web", "write_file"], "instructions": "...",
     "limits": {"searches_day": {"cap": 100, "period": "day"}, "spend_week": {"cap": 10, "period": "week"}}}"""
    d = _read(path)
    key = d["key"]
    if key in _CORE:
        raise ValueError(f"'{key}' is a built-in agent")
    spec = AgentSpec(key=key, name=d.get("name", key), room=d.get("room", "office"), role=d["role"],
                     model=d.get("model", config.OPENAI_MODEL), tools=list(d.get("tools", [])),
                     limited=bool(d.get("limits")), instructions=d.get("instructions", ""), source=source)
    if d.get("limits"):
        LIMIT_DEFAULTS[key] = {k: (v["cap"], v.get("period", "day")) for k, v in d["limits"].items()}
    AGENTS[key] = spec
    return spec


def load_goal(agent: str, goal: str, outline_text: str) -> dict:
    ws = store.get("workspaces", {})
    tree = outline.parse(outline_text)
    ws[agent] = {"goal": goal, "tree": tree, "leaf_status": outline.start(tree), "activity": []}
    store.put("workspaces", ws)
    return ws[agent]


class AgentRunner:
    def __init__(self, key: str, client=None, hub=None):
        from .hub import Hub
        self.hub = hub or Hub()          # also loads plugins
        if key not in AGENTS:
            raise KeyError(f"unknown agent '{key}'")
        self.spec = AGENTS[key]
        missing = [t for t in self.spec.tools if t not in tools.TOOLS]
        if missing:
            raise KeyError(f"agent '{key}' uses tools that aren't loaded: {missing} (is the plugin enabled?)")
        self.tool_names = list(self.spec.tools) + [n for n, t in tools.TOOLS.items()
                                                   if key in t.get("agents", []) and n not in self.spec.tools]
        tuned = os.getenv("MODEL_" + key.upper()) or (os.getenv("MODEL_CODER") if key == "product_builder" else None)
        self.model = tuned or self.spec.model
        # Determine room for this agent to check room-level provider override
        self.room = self.spec.room
        if client is None:
            from .model_clients import create_model_client, provider_for
            # Room-level override takes precedence over .env defaults
            room_override = self.hub.room_providers.get(self.room)
            self.provider = provider_for(key, self.model, room_override=room_override)
            client = create_model_client(self.provider, self.model)
        else:
            self.provider = "injected"
        self.client = client
        self.guard = LimitGuard(key) if self.spec.limited else None
        self.ctx = tools.Ctx(agent=key, hub=self.hub, guard=self.guard, search=self.hub.search)

    def system_prompt(self) -> str:
        w = store.get("workspaces", {}).get(self.spec.key)
        room = "The Office" if self.spec.room == "office" else "The Lobby"
        parts = [f"You are {self.spec.name} in {room}. {self.spec.role}", SAFETY]
        if "write_file" in self.tool_names:
            # Anything that writes files is building something a customer may see, so it gets
            # the owner's visual language. Agents that only read or report do not need it, and
            # it costs tokens in every prompt.
            parts.append(DESIGN)
        if self.spec.instructions:
            parts.append(self.spec.instructions)
        if self.spec.instructions_from:
            parts.append("Owner instructions:\n" + getattr(self.hub, self.spec.instructions_from).instructions)
        if w:
            active = [k for k, v in w["leaf_status"].items() if v == "active"]
            node = outline.find(w["tree"], active[0]) if active else None
            parts.append(f"Pinned goal: {w['goal']}\nOutline:\n{outline.dump(w['tree'])}\nActive step: {node['title'] if node else 'none'}")
        return "\n\n".join(parts)

    def _has(self, kind):
        return self.guard and kind in self.guard.snapshot()["meters"]

    def _charge(self, usage):
        if not (self.guard and usage):
            return
        pin, pout = config.model_price(self.model)
        self.guard.charge_usd((usage.input_tokens * pin + usage.output_tokens * pout) / 1_000_000)

    def run(self, task: str, max_turns: int = 8) -> str:
        try:
            if self.guard:
                if self._has("spend_week"):
                    self.guard.check("spend_week", 0.0001)
                if self._has("queries_day"):
                    self.guard.check("queries_day")
            kw = dict(model=self.model,
                      instructions=self.system_prompt(), tools=tools.schemas(self.tool_names))
            resp = self.client.responses.create(input=task, **kw)
            for _ in range(max_turns):
                if self._has("queries_day"):
                    self.guard.record("queries_day")
                self._charge(getattr(resp, "usage", None))
                calls = [o for o in resp.output if getattr(o, "type", "") == "function_call"]
                if not calls:
                    break
                outs = []
                for c in calls:
                    try:
                        result = tools.call(c.name, json.loads(c.arguments or "{}"), self.ctx)
                    except LimitExceeded as e:
                        result = {"ok": False, "error": str(e)}
                    outs.append({"type": "function_call_output", "call_id": c.call_id, "name": c.name,
                                 "output": tools.to_json(result)})
                resp = self.client.responses.create(previous_response_id=resp.id, input=outs, **kw)
            return resp.output_text
        finally:
            events.flush()


def llm_rewriter(client=None, model=None):
    """Use with Closer(personalize=...) or SupportDesk(draft=...) to have a model rewrite templates in your voice."""
    from openai import OpenAI
    client = client or OpenAI()

    def rewrite(instructions, text, item):
        who = item.get("name") or item.get("customer", "")
        r = client.responses.create(model=model or config.OPENAI_MODEL,
            instructions="Rewrite this message following the owner's rules. Keep it short and truthful. Return only the message.\n\n" + instructions,
            input=f"Recipient: {who}.\nMessage:\n{text}")
        return r.output_text.strip()
    return rewrite


llm_personalizer = llm_rewriter
