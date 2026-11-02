"""The Office — command line (both rooms).
  python run.py set-password             owner password (caps, bypass, big sweeps, refunds, ads, discounts)
  python run.py seed                     demo data so a dry run has work to do
  python run.py serve                    API + both rooms on http://127.0.0.1:8000  (/ and /lobby, docs at /docs)
  python run.py templates                print the template folders
  python run.py load <template-path>     load a template's goal + outline into its agent
  python run.py ask <agent> "<task>"     run one agent turn with its configured model provider
  python run.py tick                     one round of work across both rooms
  python run.py night --every 300        keep running rounds all night
  python run.py briefing                 print the morning briefing now
  python run.py status                   short summary of everything
  python run.py plugins                  list plugins (enabled, permissions, what they add, errors)
  python run.py plugin-enable <id>       enable a plugin (asks for the owner password if it can bill/spend/move money)
  python run.py plugin-disable <id>      disable a plugin
  python run.py plugin-new <id> --lang python|node|http|bash   create a plugin skeleton in plugins/<id>
  python run.py agents                   list all agents (built-in, agents.d/, plugins) and missing tools
  python run.py tools                    list all tools and which plugin provides them
  python run.py events                   event catalog + the last events delivered
"""
import argparse
import getpass
import json
import time

from office import agents, config, events, library, store, tools
from office.hub import Hub
from office.plugins import manager as plugins
from office.plugins import scaffold
from office.security import set_owner_password


def main():
    ap = argparse.ArgumentParser(description="The Office")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("set-password")
    sub.add_parser("seed")
    s = sub.add_parser("serve"); s.add_argument("--port", type=int, default=8000)
    sub.add_parser("templates")
    l = sub.add_parser("load"); l.add_argument("path")
    a = sub.add_parser("ask"); a.add_argument("agent", choices=list(agents.AGENTS)); a.add_argument("task")
    sub.add_parser("tick")
    n = sub.add_parser("night"); n.add_argument("--every", type=int, default=300, help="seconds between rounds")
    sub.add_parser("briefing")
    sub.add_parser("status")
    ex = sub.add_parser("export-training"); ex.add_argument("--out", default="training-export.jsonl")
    sub.add_parser("plugins")
    pe = sub.add_parser("plugin-enable"); pe.add_argument("id")
    pd = sub.add_parser("plugin-disable"); pd.add_argument("id")
    pn = sub.add_parser("plugin-new"); pn.add_argument("id"); pn.add_argument("--lang", default="python", choices=["python", "node", "http", "bash"])
    sub.add_parser("agents")
    sub.add_parser("tools")
    sub.add_parser("events")
    args = ap.parse_args()

    if args.cmd == "plugin-new":
        print("Created", scaffold(args.id, args.lang))
        return
    if args.cmd in ("plugin-enable", "plugin-disable"):
        on = args.cmd == "plugin-enable"
        p = plugins.discover().get(args.id)
        if not p:
            raise SystemExit(f"No plugin '{args.id}' in {config.PLUGINS_DIR}")
        from office.plugins import SENSITIVE
        pw = getpass.getpass("Owner password: ") if on and (p.permissions & SENSITIVE) else None
        plugins.set_enabled(args.id, on, pw)
        print(("Enabled " if on else "Disabled ") + args.id)
        return

    if args.cmd == "set-password":
        pw = getpass.getpass("New owner password: ")
        if pw != getpass.getpass("Repeat: "):
            raise SystemExit("Passwords differ.")
        set_owner_password(pw)
        print("Saved to", config.DATA / "owner.json")
        return
    if args.cmd == "serve":
        import os

        import uvicorn
        # 127.0.0.1 unless OFFICE_HOST says otherwise (the container sets 0.0.0.0 and publishes the port to localhost only)
        uvicorn.run("office.server:app", host=os.getenv("OFFICE_HOST", "127.0.0.1"), port=args.port)
        return
    if args.cmd == "templates":
        print(json.dumps(library.tree(), indent=2))
        return
    if args.cmd == "load":
        t = library.load(args.path)
        print(json.dumps(agents.load_goal(t["agent"], t["goal"], t["outline"]), indent=2))
        return

    hub = Hub()
    if args.cmd == "export-training":
        from office.export import export_training
        n = export_training(args.out)
        print(f"Wrote {n} rows to {args.out} — copy it to The Lab VM: python run.py import {args.out} --name <name> --kind sft")
        return
    if args.cmd == "plugins":
        for p in plugins.info():
            flag = "ON " if p["enabled"] else "off"
            print(f"[{flag}] {p['id']} {p['version']} — {p['description']}")
            print(f"      permissions: {', '.join(p['permissions']) or 'none'}")
            pv = p["provides"]
            print(f"      adds: tools={pv['tools']} events={pv['events']} agents={pv['agents']} adapters={pv['adapters']} templates={pv['templates']}")
            for e in p["errors"]:
                print(f"      ERROR: {e}")
        return
    if args.cmd == "agents":
        for a in agents.AGENTS.values():
            miss = [t for t in a.tools if t not in tools.TOOLS]
            print(f"{a.key:18} {a.room:6} {a.source:16} tools={len(a.tools)}" + (f"  MISSING {miss}" if miss else ""))
        return
    if args.cmd == "tools":
        for n, t in tools.TOOLS.items():
            print(f"{n:22} {t.get('plugin', 'core'):18} {t['schema']['description'][:70]}")
        return
    if args.cmd == "events":
        for k, v in events.EVENTS.items():
            print(f"{k:20} {v}")
        print("\nRecent:")
        for e in store.get("event_log", [])[-20:]:
            print(f"  {e['t']} {e['event']:18} → {', '.join(e['delivered']) or '(no listeners)'}")
        return
    if args.cmd == "seed":
        from office.seed import seed
        print("\n".join(seed(hub)))
        events.flush()
    elif args.cmd == "ask":
        print(agents.AgentRunner(args.agent, hub=hub).run(args.task))
    elif args.cmd == "tick":
        print("\n".join(hub.tick()) or "nothing to do")
    elif args.cmd == "night":
        print(f"Night shift started (DRY_RUN={config.DRY_RUN}). Ctrl+C to stop.")
        while True:
            for e in hub.tick():
                print(time.strftime("%H:%M"), e)
            time.sleep(args.every)
    elif args.cmd == "briefing":
        print(hub.watchdog.briefing())
    elif args.cmd == "status":
        s = hub.snapshot()
        print(json.dumps({"working": s["working"],
                          "ledger": {k: s["ledger"][k] for k in ("outstanding", "unswept", "pending_sweep")},
                          "deals": len(s["closer"]["deals"]), "support_open": s["support"]["open"],
                          "campaigns_live": s["campaigns"]["live"], "at_risk": len(s["retention"]["at_risk"]),
                          "needs_you": [f["text"] for f in s["watchdog"]["findings"] if f["level"] == "alert"]}, indent=2))


if __name__ == "__main__":
    main()
