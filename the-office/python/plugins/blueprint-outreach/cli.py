"""Blueprint Outreach from the command line (run from the python/ folder):
  python plugins/blueprint-outreach/cli.py pending
  python plugins/blueprint-outreach/cli.py release <lead id or name>"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from office import events, tools  # noqa: E402
from office.hub import Hub  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    s = ap.add_subparsers(dest="cmd", required=True)
    s.add_parser("pending")
    r = s.add_parser("release"); r.add_argument("lead")
    x = ap.parse_args()
    hub = Hub()
    ctx = tools.Ctx(agent="quick", hub=hub)
    name, args = {"pending": ("blueprints_pending", {}),
                  "release": ("release_blueprint", {"lead": getattr(x, "lead", "")})}[x.cmd]
    out = tools.call(name, args, ctx)
    events.flush()
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
