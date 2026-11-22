"""Wire the room pages to the real engine.

Two things the master design could not know, because it was written before the
engine existed:

1. Every room is reachable. The rail shipped with The Docket, The Lab, Chambers
   and The Brain, but office1/office2/cockpit had routes and no way to click to
   them -- you could only reach them by typing a URL.
2. Products are downloadable. The Coder writes each product into
   workspace/product_builder/mvp/<slug>/, and /api/products/{slug}/download
   returns it as a .zip. Nothing in the UI linked to it, so a finished product
   was invisible.

This runs after room_theme.py: it patches the master design once, then regenerates
every themed room from it so the palettes stay consistent.

Usage:
    python tools/room_build.py --all        # patch master, then rebuild every room
    python tools/room_build.py --patch src  # copy the patched master to src/
    python tools/room_build.py --list
"""


from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from room_theme import HTML_DIR, MASTER, PALETTES, load_template, remap, write_room  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

# The rail entries the master shipped, in order, and the ones we need to add.
NAV_ANCHOR = "['nav-brain','icon-brain','The Brain']"
NAV_EXTRA = ("['nav-office1','icon-rocket','Office 1'],"
             "['nav-office2','icon-flask','Office 2'],"
             "['nav-cockpit','icon-cpu','Cockpit']")
ROUTE_ANCHOR = "'nav-brain':'/ideas'"
ROUTE_EXTRA = "'nav-office1':'/office1','nav-office2':'/office2','nav-cockpit':'/cockpit'"

# Recolouring a room does not rename it. The rail calls these Office 1, Office 2 and Cockpit,
# but every generated page inherited the master's <title>The Docket</title>, so three different
# rooms all announced themselves as the same place in the browser tab. Set here so a
# regeneration cannot revert it.
ROOM_TITLES = {
    "office1": "Office 1",
    "office2": "Office 2",
    "cockpit": "Cockpit",
}


def set_title(path: Path, title: str) -> None:
    """Rewrite a page's <title>. Safe to call repeatedly."""
    raw = path.read_text(encoding="utf-8")
    new = re.sub(r"<title>[^<]*</title>", f"<title>{title}</title>", raw, count=1)
    if new != raw:
        path.write_text(new, encoding="utf-8")

# Where the app renders its own header actions; the download control goes beside it.
PANEL_ANCHOR = "workFilesCount=KEYS.map(k=>(s.workspaceFiles[k]||[]).length).reduce((a,b)=>a+b,0);"

# The poll loop already clears lastError on a good refresh. Hook the health check into the
# same place so a plugin or room that failed to load shows up in the header instead of only
# in a server log nobody reads. modeLabel already renders lastError as a red ERROR.
HEALTH_ANCHOR = "this.setState({srv,agentList,eventsRecent:ev.recent||[],workspaceFiles:wsFiles,lastError:null});"

# Where the poll loop fires, so products refresh on the same 4s cadence as everything else.
POLL_ANCHOR = "this._iv=setInterval(()=>{if(this.state.live)this.refresh();},4000);"

# The component reads s.products; without it in the initial state the panel renders empty
# until the first poll comes back.
STATE_ANCHOR = "srv:null, agentList:[], eventsRecent:[], workspaceFiles:{}, templates:{}, templateOpen:null,"
STATE_EXTRA = " products:[], health:null, jobs:{},"

# The PROJECTS panel shipped as one hardcoded row whose click handler did nothing, so a
# finished product was never listed no matter how many the Coder built. This replaces the
# constant with a live list from /api/products.
_PROJECTS_OLD = "const projects=[['Agent workspace','office + lobby \u00b7 local']];"
_PROJECTS_NEW = (
    "const projects=(s.products||[]).map(p=>[p.slug,"
    "(p.status||'unknown')+' \u00b7 '+p.files+' file'+(p.files===1?'':'s')+' \u00b7 '+(p.bytes/1024).toFixed(1)+' KB'"
    "+(p.has_readme?'':' \u00b7 no README')]);"
)

# The render. Every row used to get onClick:()=>{} -- clicking a project did nothing at all.
_PROJECTS_RENDER_OLD = "projects:projects.map(([name,meta],i)=>({name,meta,bg:'transparent',onClick:()=>{}})),"
_PROJECTS_RENDER_NEW = (
    "projects:projects.map(([name,meta],i)=>({name,meta,"
    "bg:'transparent',pad:'14px',icon:'icon-package',"
    "onClick:()=>this.setState({jobs:{...this.state.jobs,product:name}}),"
    "dl:()=>{location.href='/api/products/'+encodeURIComponent(name)+'/download';},"
    "dlTitle:'Download '+name+' as a .zip'})),"
)

# Customer Finder -> Coder, page half. The backend AgentSpec is renamed to match, because the
# label is read from the server and a UI-only rename would revert on the next poll.
_RENAME_OLD = "AGENT_COLOR={customer_finder:'#39ff14',product_builder:'#82f182',"
_RENAME_NEW = "AGENT_COLOR={customer_finder:'#82f182',product_builder:'#82f182',"
_RENAME_MSG_OLD = ("[!working.customer_finder&&'Customer Finder',!working.product_builder&&'Product Builder']")
_RENAME_MSG_NEW = ("[!working.customer_finder&&'Coder',!working.product_builder&&'Product Builder']")



# Kept as one line so it splices into the minified bundle without breaking it.
_PRODUCTS_JS = (
    ";const officeProducts=async()=>{try{const r=await fetch('/api/products');if(!r.ok)throw new Error('HTTP '+r.status);"
    "const d=await r.json();return d.products||[]}catch(e){this.setState({lastError:'products: '+e.message});return[]}};"
    "this.officeProducts=officeProducts.bind(this);"
    ";const officeHealth=async()=>{try{const r=await fetch('/api/health');const d=await r.json();"
    "return{ok:d.ok!==false,items:d.items||[],agents:d.agents}}catch(e){"
    "return{ok:false,items:[{kind:'server',name:'engine',severity:'broken',error:'the engine is not answering ('+e.message+')'}],agents:0}}};"
    "this.officeHealth=officeHealth.bind(this);"
        ";const officeLoadProducts=async()=>{const ps=await officeProducts.call(this);this.setState({products:ps})};"
        "this.officeLoadProducts=officeLoadProducts.bind(this);"
)

# Replaces the success branch of refresh(). Same state update, plus the health check, so a
# broken plugin surfaces as ERROR in the header rather than looking like a healthy night.
_HEALTH_JS = (
    "this.setState({srv,agentList,eventsRecent:ev.recent||[],workspaceFiles:wsFiles,lastError:null});"
    "officeHealth.call(this).then(h=>{"
    "const faults=(h.items||[]).filter(i=>i.severity===\x27broken\x27||i.severity===\x27degraded\x27);"
    "this.setState({health:h,"
    # A fault is red. An idle office is not a fault -- nothing crashed, there is simply no
    # work queued -- so it gets its own amber status rather than reading as an error.
    "lastError:faults.length?faults.map(i=>i.name+\x27: \x27+(i.error||i.severity)).join(\x27 | \x27):null,"
    "idleNote:h.state===\x27idle\x27?\x27IDLE: no agent is working and no goal is set\x27:null});"
    "}));"
)


def patch_template(tpl: str) -> tuple[str, list[str]]:
    """Add the rail entries, the downloadable-products panel, and the Coder rename.

    Every step reports what it did. A step whose anchor is missing is reported as MISSING
    instead of being skipped quietly -- an anchor that silently no-ops is how the PROJECTS
    panel stayed fake through a run that claimed it had been patched.
    """
    done: list[str] = []
    missing: list[str] = []

    def apply(label: str, old: str, new: str) -> None:
        """Replace old with new once."""
        nonlocal tpl
        if old not in tpl:
            if new[:60] in tpl:
                done.append(label + " (already applied)")
            else:
                missing.append(label)
            return
        tpl = tpl.replace(old, new, 1)
        done.append(label)

    def apply_once(label: str, anchor: str, addition: str) -> None:
        """Append an addition after an anchor, but never twice.

        Anchors that receive more than one addition (the fetcher block, the poll loop) need
        this. Guarding on a nearby symbol rather than on the added text itself is how the
        fetcher block ended up declared twice.
        """
        nonlocal tpl
        if addition in tpl:
            done.append(label + " (already applied)")
            return
        if anchor not in tpl:
            missing.append(label)
            return
        tpl = tpl.replace(anchor, anchor + addition, 1)
        done.append(label)

    apply("rail entries for office1/office2/cockpit", NAV_ANCHOR, NAV_ANCHOR + "," + NAV_EXTRA)
    apply("room routes for office1/office2/cockpit", ROUTE_ANCHOR, ROUTE_ANCHOR + "," + ROUTE_EXTRA)
    apply_once("product + health fetchers", PANEL_ANCHOR, _PRODUCTS_JS)
    apply("PROJECTS panel lists real products", _PROJECTS_OLD, _PROJECTS_NEW)
    apply("product rows clickable + downloadable", _PROJECTS_RENDER_OLD, _PROJECTS_RENDER_NEW)
    apply("health check in the poll loop", HEALTH_ANCHOR, _HEALTH_JS)
    apply_once("products refreshed on the poll loop", POLL_ANCHOR, " officeLoadProducts.call(this);")
    apply_once("products/health/jobs in initial state", STATE_ANCHOR, STATE_EXTRA)
    apply("Customer Finder -> Coder colour", _RENAME_OLD, _RENAME_NEW)
    apply("Customer Finder -> Coder message", _RENAME_MSG_OLD, _RENAME_MSG_NEW)

    # A base page may already carry an earlier copy of a block, so appending can declare the
    # same const twice. Two declarations is a SyntaxError that only shows up in the browser --
    # fail here instead of shipping a page that will not run.
    for _name in ("officeProducts", "officeHealth", "officeLoadProducts"):
        _n = tpl.count("const " + _name + "=")
        if _n > 1:
            raise SystemExit(
                f"the page would declare const {_name} {_n} times, which is a SyntaxError. "
                "Re-run from a clean master."
            )
        if _n == 1:
            done.append(_name + " declared once")

    if missing:
        raise SystemExit("these anchors were NOT found, so these changes were NOT applied:\n"
                         + "\n".join("  - " + m for m in missing))
    return tpl, done
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Wire nav + product downloads into the room pages.")
    ap.add_argument("--all", action="store_true", help="patch the master and rebuild every themed room")
    ap.add_argument("--patch", metavar="SRC", help="patch SRC in place")
    ap.add_argument("--list", action="store_true", help="show what would be patched")
    args = ap.parse_args(argv)

    rooms = {
        "office1": "slate",
        "office2": "plum",
        "cockpit": "steel",
    }

    if args.list or not (args.all or args.patch):
        print(f"master      : {MASTER}")
        print(f"themed rooms: {', '.join(f'{r} ({p})' for r, p in rooms.items())}")
        print("patches     : " + "; ".join([f"rail entry for {r}" for r in rooms]))
        return 0

    target = HTML_DIR / (args.patch or MASTER)
    if not target.exists():
        raise SystemExit(f"source not found: {target}")

    raw = target.read_text(encoding="utf-8")
    tpl, _ = load_template(raw)
    patched, notes = patch_template(tpl)

    changed = patched != tpl
    for n in notes:
        print(f"  - {n}")

    if not changed:
        print("nothing to do")
        return 0

    # Rebuild the target, then every themed room from the patched master so the
    # palettes stay derived from the same source.
    if args.patch:
        _write(target.name, patched, raw, PALETTES["green"])
        print(f"patched {target.name}")
        return 0

    # --all: write the patched master, then re-theme each room from it.
    master_raw = raw
    m_tpl = patched
    tmp = HTML_DIR / "_master_patched.html"
    _write(tmp.name, m_tpl, master_raw, PALETTES["green"])
    master_html = tmp.read_text(encoding="utf-8")

    for room, palette in rooms.items():
        r_tpl, raw_r = load_template(master_html)
        themed, changes = remap(r_tpl, PALETTES[palette])
        out = write_room(room, themed, raw_r, PALETTES[palette])
        set_title(out, ROOM_TITLES[room])
        print(f"  {out.name}: re-themed {changes} tokens, title '{ROOM_TITLES[room]}'")

    tmp.unlink(missing_ok=True)
    # The master itself is written last so the themed rooms are derived from the
    # temp copy and never from a half-written master.
    _write(MASTER, m_tpl, master_raw, PALETTES["green"])
    print(f"patched {MASTER}")
    return 0


def _write(name: str, template: str, raw: str, palette: dict[str, str]) -> Path:
    encoded = json.dumps(template).replace("</", "<\\u002F")
    new_html = re.sub(
        r'(<script type="__bundler/template">).*?(</script>)',
        lambda m: m.group(1) + encoded + m.group(2),
        raw,
        count=1,
        flags=re.S,
    )
    master = PALETTES["green"]
    for role in ("bg", "accent"):
        new_html = re.sub(re.escape(master[role]), palette[role], new_html, flags=re.I)
    out = HTML_DIR / name
    out.write_text(new_html, encoding="utf-8")
    return out


if __name__ == "__main__":
    sys.exit(main())

