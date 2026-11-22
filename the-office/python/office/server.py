"""HTTP API for both rooms (and for you, curl, or other agents). Run: python run.py serve  → docs at /docs"""
import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import agents, coinbase_business, config, events, library, outline, problems, store
from .hub import Hub
from .limits import LimitExceeded, LimitGuard
from .plugins import manager as plugins
from .security import PasswordRequired

app = FastAPI(title="The Office")
hub = Hub()

# Which env var each selectable provider needs. Used to reject a provider up front
# instead of accepting it and letting every later run fail silently.
_PROVIDER_KEYS = {
    "": "",
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "foundry": "FOUNDRY_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
    "xai": "XAI_API_KEY",
    "grok": "XAI_API_KEY",
    "google": "GEMINI_API_KEY",
    "gemini": "GEMINI_API_KEY",
}
_ROOM_PROVIDER_KEYS = ("office", "lobby", "counsel", "cockpit")

# Restore any provider chosen in an earlier session.
hub.room_providers.update(store.get("room_providers", {}) or {})


@app.middleware("http")
async def deliver_events(request: Request, call_next):
    resp = await call_next(request)
    events.flush()          # plugins react after every API call
    return resp


class Pw(BaseModel):
    password: str


class Cap(BaseModel):
    kind: str
    cap: float
    password: str


class Text(BaseModel):
    text: str


class Goal(BaseModel):
    goal: str
    outline: str


class Reply(BaseModel):
    text: str
    signed: bool = False


class Ticket(BaseModel):
    customer: str
    contact: str
    text: str
    email: str = ""
    channel: str = "Email"
    subject: str = ""
    mrr: float = 0


class Campaign(BaseModel):
    name: str
    channel: str
    title: str
    body: str
    audience: int = 0
    scheduled_for: str | None = None


class Ads(BaseModel):
    budget_usd: float
    targeting: str = ""


class Account(BaseModel):
    account_id: str
    name: str
    contact: str
    email: str
    plan: str = "monthly"
    mrr: float = 0
    last_active: float | None = None
    usage_30d: int = 0
    tickets_30d: int = 0
    status: str = "active"


class Toggle(BaseModel):
    on: bool


@app.exception_handler(PasswordRequired)
async def _pw(_, e):
    return JSONResponse({"error": str(e)}, status_code=401)


@app.exception_handler(LimitExceeded)
async def _lim(_, e):
    return JSONResponse({"error": str(e)}, status_code=429)


@app.exception_handler(StopIteration)
async def _nf(_, e):
    return JSONResponse({"error": "not found"}, status_code=404)


@app.exception_handler(Exception)
async def _err(_, e):
    # Surface the real error (e.g. a missing OPENAI_API_KEY) instead of a bare 500 with no body,
    # so the UI can show the owner what actually went wrong.
    return JSONResponse({"error": f"{type(e).__name__}: {e}"}, status_code=500)


# ---------------- rooms
#
# Each room is the master design in its own palette, built by
# tools/room_theme.py. A room whose page has not been generated yet falls back
# to the master so the route never 404s (which is what silently broke /brain).
_ROOMS = {
    "office": "The Office.html",
    "office1": "The Office1.html",
    "office2": "The Office2.html",
    "cockpit": "The Cockpit.html",
    "lobby": "The Lobby.html",
    "counsel": "The Counsel.html",
}


def _room_page(name: str) -> FileResponse:
    page = config.HTML_DIR / _ROOMS[name]
    if not page.exists():
        page = config.HTML_DIR / _ROOMS["office"]
    return FileResponse(page)


@app.get("/")
def office():
    return _room_page("office")


@app.get("/office1")
def office1():
    return _room_page("office1")


@app.get("/office2")
def office2():
    return _room_page("office2")


@app.get("/cockpit")
def cockpit():
    return _room_page("cockpit")


@app.get("/lobby")
def lobby():
    return _room_page("lobby")


@app.get("/counsel")
def counsel():
    return _room_page("counsel")


config.WORKSPACE.mkdir(parents=True, exist_ok=True)
app.mount("/workspace", StaticFiles(directory=config.WORKSPACE), name="workspace")


@app.get("/api/state")
def state():
    return {"agents": {k: {"name": a.name, "room": a.room, "source": a.source} for k, a in agents.AGENTS.items()},
            "limits": {k: LimitGuard(k).snapshot() for k, a in agents.AGENTS.items() if a.limited},
            "health": problems.summary(), **hub.snapshot()}


@app.get("/api/rooms")
def rooms():
    """Which agents belong to which room, and where each one's files actually live.

    Before this, a room was only a colour. Nothing connected a page to the agents
    working for it, so "the Coder is in Office 1" was not a fact the engine could
    answer -- the workspace on disk had no room attached to it. This makes the
    location real: each room lists its agents, and each agent carries the
    filesystem path its files are written to.
    """
    by_room: dict[str, list] = {}
    for key, spec in sorted(agents.AGENTS.items()):
        ws = (config.WORKSPACE / key).resolve()
        # A room with no agents on disk still has to appear, so the UI can say so
        # instead of showing an empty panel with no explanation.
        entry = {
            "key": key,
            "name": spec.name,
            "source": spec.source,
            "limited": spec.limited,
            "workspace": str(ws),
            "files": len([p for p in ws.rglob("*") if p.is_file()]) if ws.is_dir() else 0,
            "working": bool(hub.working().get(key)),
        }
        by_room.setdefault(spec.room, []).append(entry)

    # The routed rooms, and which of them the rail can actually reach.
    routes = {"office": "/", "office1": "/office1", "office2": "/office2",
              "cockpit": "/cockpit", "lobby": "/lobby", "counsel": "/counsel"}
    return {
        "rooms": [
            {"room": r, "route": routes.get(r, ""),
             "page": _ROOMS.get(r, ""),
             "page_exists": (config.HTML_DIR / _ROOMS[r]).exists() if r in _ROOMS else False,
             "agents": by_room.get(r, [])}
            for r in routes
        ],
        "unassigned": [k for k, a in agents.AGENTS.items()
                       if a.room not in routes],
    }


@app.get("/api/health")
def health():
    """Everything that failed to load, plus whether any work is actually happening.

    Two different questions, and conflating them is what made this endpoint lie:
    "did everything load?" and "is the office doing anything?". A page can load
    perfectly and still do nothing at all, because an agent only works once it has
    a pinned goal or someone explicitly runs it. Reporting load-success as `ok`
    told the owner the office was fine while every agent sat idle.

    `ok` therefore requires both: nothing failed to load AND work is in progress
    or at least queued. `state` names which of the three situations this is.
    """
    items = problems.all()
    missing_rooms = [r for r, page in _ROOMS.items() if not (config.HTML_DIR / page).exists()]
    if missing_rooms:
        for r in missing_rooms:
            items.append({
                "kind": "room", "name": r, "severity": "degraded",
                "error": f"{_ROOMS[r]} has not been generated",
                "detail": "route serves the master design as a fallback",
                "at": 0,
            })

    working = hub.working()
    running = sorted(k for k, v in working.items() if v)
    goals = store.get("workspaces", {}) or {}

    # An agent is "queued" when it has a goal loaded; it will work on the next run.
    queued = sorted(k for k in goals if k not in running)

    if running:
        state, idle_note = "working", None
    elif goals:
        state, idle_note = "queued", (
            f"{len(goals)} agent(s) have a goal loaded but are not running right now."
        )
    else:
        state, idle_note = "idle", (
            "No agent is working and no agent has a goal, so nothing will happen on its own. "
            "Run an agent, or give one a goal, to start work."
        )

    if idle_note:
        items.append({
            "kind": "office", "name": "activity", "severity": "idle",
            "error": idle_note,
            "detail": f"providers: " + ", ".join(f"{r}={p or 'none'}" for r, p in sorted(hub.room_providers.items())),
            "at": 0,
        })

    counts: dict[str, int] = {}
    for i in items:
        counts[i["severity"]] = counts.get(i["severity"], 0) + 1

    # `idle` is a warning, not a failure: the office loaded correctly, it is just
    # not doing anything. Anything in `broken`/`degraded` is a real fault.
    faults = [i for i in items if i["severity"] in ("broken", "degraded")]

    return {
        "ok": not faults and bool(running),
        "state": state,
        "working": working,
        "running": running,
        "queued": queued,
        "count": len(items),
        "faults": len(faults),
        "by_severity": counts,
        "agents": len(agents.AGENTS),
        "rooms": {r: (config.HTML_DIR / page).exists() for r, page in _ROOMS.items()},
        "items": items,
    }


@app.post("/api/tick")
def tick():
    return {"events": hub.tick()}


# ---------------- per-room provider override
class RoomProvider(BaseModel):
    provider: str


@app.get("/api/provider/{room}")
def get_room_provider(room: str):
    return {"room": room, "provider": hub.room_providers.get(room, "")}


@app.get("/api/providers")
def list_providers():
    """Every selectable provider and whether its credential is present, so the UI can
    show why a provider is unusable instead of letting a run fail silently later."""
    return {"providers": [{"name": p, "ready": bool(_PROVIDER_KEYS[p]) and bool(os.getenv(_PROVIDER_KEYS[p]))
                           } for p in sorted(_PROVIDER_KEYS)],
            "rooms": {r: hub.room_providers.get(r, "") for r in _ROOM_PROVIDER_KEYS}}


@app.post("/api/provider/{room}")
def set_room_provider(room: str, r: RoomProvider):
    if room not in _ROOM_PROVIDER_KEYS:
        raise HTTPException(400, f"room must be one of: {', '.join(sorted(_ROOM_PROVIDER_KEYS))}")
    name = r.provider.lower().strip()
    if name not in _PROVIDER_KEYS:
        raise HTTPException(400, f"unknown provider '{r.provider}'")
    if name and not os.getenv(_PROVIDER_KEYS[name]):
        raise HTTPException(400, f"provider '{name}' needs {_PROVIDER_KEYS[name]} in the environment before it can be used")
    hub.room_providers[room] = name
    store.put("room_providers", hub.room_providers)
    return {"room": room, "provider": name}


# ---------------- agents
@app.post("/api/agents/{key}/run")
def run(key: str, t: Text):
    if key not in agents.AGENTS:
        raise HTTPException(404)
    return {"reply": agents.AgentRunner(key, hub=hub).run(t.text)}


@app.post("/api/agents/{key}/goal")
def set_goal(key: str, g: Goal):
    return agents.load_goal(key, g.goal, g.outline)


class Advance(BaseModel):
    note: str = "Owner manually advanced this step"


@app.post("/api/agents/{key}/advance")
def advance_step(key: str, a: Advance):
    """Owner override: mark the active outline step done and move to the next one
    (same effect as the agent's own 'complete_step' tool — see tools.py)."""
    ws = store.get("workspaces", {})
    w = ws.get(key)
    if not w:
        raise HTTPException(404, "No outline loaded for this agent")
    w["leaf_status"] = outline.advance(w["tree"], w["leaf_status"])
    w.setdefault("activity", []).append(a.note)
    store.put("workspaces", ws)
    return w


def _workspace_path(key: str, path: str = ".") -> Path:
    if key not in agents.AGENTS:
        raise HTTPException(404)
    root = (config.WORKSPACE / key).resolve()
    root.mkdir(parents=True, exist_ok=True)
    p = (root / path).resolve()
    if p != root and root not in p.parents:
        raise HTTPException(400, "Path escapes the agent workspace")
    return p


@app.get("/api/agents/{key}/workspace")
def workspace_files(key: str):
    """Read-only listing of what this agent has written to its own workspace."""
    root = _workspace_path(key)
    return [str(p.relative_to(root)) for p in sorted(root.rglob("*")) if p.is_file()][:500]


@app.get("/api/agents/{key}/workspace/{path:path}")
def workspace_file(key: str, path: str):
    p = _workspace_path(key, path)
    if not p.is_file():
        raise HTTPException(404)
    return {"content": p.read_text(errors="replace")}


# ---------------- products you can actually download
#
# The Coder writes each product into workspace/product_builder/mvp/<slug>/. These endpoints
# turn that folder into something a human can take away, so "the Coder finished a product"
# ends in a downloadable artifact instead of a claim.
_BUILDER = "product_builder"
_MVP_DIRS = ("mvp", "products", "builds")


def _product_dir(slug: str) -> Path:
    if not slug or "/" in slug or "\\" in slug or slug in (".", ".."):
        raise HTTPException(400, "bad product slug")
    root = (config.WORKSPACE / _BUILDER).resolve()
    for name in _MVP_DIRS:
        p = (root / name / slug).resolve()
        if p.is_dir():
            return p
    raise HTTPException(404, f"no built product '{slug}' in the Coder's workspace")


def _product_files(root: Path) -> list[dict]:
    out = []
    for f in sorted(root.rglob("*")):
        if f.is_file():
            out.append({"path": str(f.relative_to(root)).replace("\\", "/"), "bytes": f.stat().st_size})
    return out


@app.get("/api/products")
def products():
    """Every product the Coder has written to disk, with its pipeline status if we know it.

    Reads the filesystem rather than the pipeline, because a product that exists on disk is
    downloadable even when the pipeline state was never updated."""
    root = config.WORKSPACE / _BUILDER
    status = {}
    try:
        lab = plugins.plugins.get("opportunity-lab")
        if lab:
            pipeline = lab.module("pipeline")
            for slug, r in pipeline.by_status(*pipeline.FLOW.keys()):
                status[slug] = r.get("status")
    except Exception as e:
        problems.record("product-status", "opportunity-lab", e, detail="pipeline status unavailable")

    out = []
    for name in _MVP_DIRS:
        d = root / name
        if not d.is_dir():
            continue
        for child in sorted(d.iterdir()):
            if not child.is_dir():
                continue
            files = _product_files(child)
            out.append({
                "slug": child.name,
                "dir": f"{name}/{child.name}",
                "status": status.get(child.name, "unknown"),
                "files": len(files),
                "bytes": sum(f["bytes"] for f in files),
                "has_readme": any(f["path"].lower().startswith("readme") for f in files),
                "download": f"/api/products/{child.name}/download",
            })
    return {"products": out, "count": len(out)}


@app.get("/api/products/{slug}")
def product(slug: str):
    root = _product_dir(slug)
    return {"slug": slug, "dir": str(root), "files": _product_files(root)}


@app.get("/api/products/{slug}/download")
def download_product(slug: str):
    """A .zip of the product folder — the artifact a person downloads and uses."""
    root = _product_dir(slug)
    safe = "".join(c if c.isalnum() or c in "-._" else "-" for c in slug).strip("-") or "product"
    tmp = Path(config.DATA) / "downloads"
    tmp.mkdir(parents=True, exist_ok=True)
    target = tmp / f"{safe}.zip"
    _zip_dir(root, target)
    return FileResponse(target, media_type="application/zip", filename=f"{safe}.zip")


def _zip_dir(root: Path, target: Path) -> None:
    """Zip a product folder. Fixed timestamps keep the bytes stable so a rebuild of the
    same product produces an identical archive."""
    import zipfile
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob("*")):
            if f.is_file():
                info = zipfile.ZipInfo(str(f.relative_to(root)).replace("\\", "/"), (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                z.writestr(info, f.read_bytes())


# ---------------- limits
@app.post("/api/limits/{key}/cap")
def set_cap(key: str, c: Cap):
    LimitGuard(key).set_cap(c.kind, c.cap, c.password)
    return LimitGuard(key).snapshot()


@app.post("/api/limits/{key}/bypass")
def bypass(key: str, p: Pw, hours: float = 24):
    LimitGuard(key).bypass(hours, p.password)
    return LimitGuard(key).snapshot()


@app.post("/api/limits/{key}/end-bypass")
def end_bypass(key: str):
    LimitGuard(key).end_bypass()
    return LimitGuard(key).snapshot()


# ---------------- The Office: ledger + closer
@app.post("/api/ledger/sweep")
def sweep():
    return hub.ledger.request_sweep()


@app.post("/api/ledger/sweep/approve")
def approve(p: Pw):
    return hub.ledger.approve_sweep(p.password)


@app.post("/api/ledger/sweep/hold")
def hold():
    hub.ledger.hold_sweep()
    return {"ok": True}


@app.post("/api/ledger/invoices/{inv_id}/paid")
def paid(inv_id: str):
    return hub.ledger.mark_paid(inv_id)


@app.post("/api/ledger/invoices/{inv_id}/remind")
def remind(inv_id: str):
    hub.ledger.remind(inv_id)
    return {"id": inv_id, "reminded": True}


@app.post("/api/webhooks/coinbase-business")
async def coinbase_business_webhook(request: Request):
    """Point a Coinbase Business webhook subscription (checkout.payment.* events) at this URL.
    Rejects anything that doesn't verify against COINBASE_BUSINESS_WEBHOOK_SECRET — an unverified
    webhook can be forged, so nothing here is trusted before the signature check."""
    raw = await request.body()
    if not coinbase_business.verify_webhook_signature(raw, request.headers.get("x-webhook-signature", "")):
        raise HTTPException(400, "invalid signature")
    event = json.loads(raw)
    if event.get("eventType") == "checkout.payment.success" and event.get("status") == "COMPLETED":
        inv_id = (event.get("metadata") or {}).get("invoice_id")
        if inv_id:
            hub.ledger.mark_paid(inv_id)
    return {"ok": True}



# ---------------- templates
@app.get("/api/templates")
def templates():
    return library.tree()


@app.post("/api/templates")
def save_template(t: dict):
    return {"path": library.save(t)}


@app.post("/api/templates/{path:path}/load")
def load_template(path: str):
    t = library.load(path)
    return agents.load_goal(t["agent"], t["goal"], t["outline"])


@app.get("/api/templates/{path:path}")
def template(path: str):
    return library.load(path)


@app.delete("/api/templates/{path:path}")
def delete_template(path: str):
    library.delete(path)
    return {"ok": True}


# ---------------- plugins, agents, events
class PluginToggle(BaseModel):
    password: str | None = None


@app.get("/api/plugins")
def list_plugins():
    return plugins.info()


@app.post("/api/plugins/{pid}/enable")
def enable_plugin(pid: str, t: PluginToggle):
    plugins.set_enabled(pid, True, t.password)
    _rebuild()
    return plugins.info()


@app.post("/api/plugins/{pid}/disable")
def disable_plugin(pid: str):
    plugins.set_enabled(pid, False)
    _rebuild()
    return plugins.info()


@app.post("/api/plugins/reload")
def reload_plugins():
    plugins.load(force=True)
    _rebuild()
    return plugins.info()


def _rebuild():
    global hub
    hub = Hub()   # re-pick adapters after plugin changes


@app.get("/api/agents")
def list_agents():
    from . import tools
    return [{"key": a.key, "name": a.name, "room": a.room, "source": a.source, "tools": a.tools, "model": a.model,
             "missing_tools": [t for t in a.tools if t not in tools.TOOLS]} for a in agents.AGENTS.values()]


@app.get("/api/tools")
def list_tools():
    from . import tools
    return [{"name": n, "plugin": t.get("plugin", "core"), "description": t["schema"]["description"]} for n, t in tools.TOOLS.items()]


@app.get("/api/events")
def event_catalog():
    return {"catalog": events.EVENTS, "recent": store.get("event_log", [])[-100:]}


# ---------------- Opportunity Lab: the owner's ideas page (plugin opportunity-lab)
from fastapi.responses import HTMLResponse  # noqa: E402
from .security import require as _require_password  # noqa: E402


class IdeaAction(BaseModel):
    password: str
    skip_test: bool = False
    test_type: str | None = None
    threshold: int | None = None
    listing_url: str | None = None
    reason: str = "owner"


def _pipeline():
    """The pipeline behind /ideas.

    the-brain and opportunity-lab both expose one. Prefer the-brain when it is actually
    enabled, but never hand back a disabled plugin's module — that returned a pipeline whose
    routes were not mounted, so /ideas answered 404 while every other page looked healthy.
    """
    found = plugins.discover()
    for pid in ("the-brain", "opportunity-lab"):
        p = found.get(pid)
        if p and plugins.is_enabled(p):
            return p.module("pipeline")
    raise HTTPException(404, "Enable the opportunity-lab plugin first")


@app.get("/ideas", response_class=HTMLResponse)
def ideas_page():
    return _pipeline().ideas_html()


@app.get("/ideas/{slug}", response_class=HTMLResponse)
def idea_page(slug: str):
    return _pipeline().idea_page(slug)


@app.post("/api/ideas/{slug}/{action}")
def idea_action(slug: str, action: str, a: IdeaAction):
    _require_password(a.password)
    P = _pipeline()
    try:
        if action == "pick":
            r = P.owner_pick(slug, a.skip_test, a.test_type, a.threshold)
        elif action == "listed":
            r = P.owner_listed(slug, a.listing_url or "")
        elif action == "kill":
            r = P.owner_kill(slug, a.reason)
        else:
            raise HTTPException(404)
    except P.BadMove as e:
        raise HTTPException(400, str(e))
    return {"slug": slug, "status": r["status"]}
