"""Redesign Leads from the command line (run from the python/ folder):
  python plugins/redesign-leads/cli.py find "dentists" "Austin, TX" [--limit 30]
  python plugins/redesign-leads/cli.py audit https://example.com
  python plugins/redesign-leads/cli.py pending
  python plugins/redesign-leads/cli.py mockup <lead id or name> <mockup url>"""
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
    f = s.add_parser("find"); f.add_argument("niche"); f.add_argument("city"); f.add_argument("--limit", type=int, default=20)
    a = s.add_parser("audit"); a.add_argument("url")
    s.add_parser("pending")
    m = s.add_parser("mockup"); m.add_argument("lead"); m.add_argument("url")
    x = ap.parse_args()
    hub = Hub()
    ctx = tools.Ctx(agent="redesign_scout", hub=hub)
    args = {"find": ("find_redesign_leads", lambda: {"niche": x.niche, "city": x.city, "limit": x.limit}),
            "audit": ("audit_website", lambda: {"url": x.url}),
            "pending": ("mockups_needed", lambda: {}),
            "mockup": ("attach_mockup", lambda: {"lead": x.lead, "url": x.url})}[x.cmd]
    out = tools.call(args[0], args[1](), ctx)
    events.flush()
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
