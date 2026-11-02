"""Blueprint Outreach: first emails built around a design sketch Julian wrote from public information.

    Hunter finds a lead (save_lead) and the sources he read
      -> Julian writes workspace/julian/blueprints/<lead>.md
      -> Quick calls draft_blueprint_outreach(lead, blueprint_file, focus_area, basis)
           a safety check runs; problems are returned and nothing is queued
           otherwise the draft is saved to workspace/quick/drafts/ and the owner is told
      -> the owner reads it and releases it:  python plugins/blueprint-outreach/cli.py release <lead>
      -> the Closer sends the first touch on its next step (still DRY_RUN until you switch it off)

Nothing here invents facts: every number in the email must appear in the sources Quick lists, and the
sender name and postal address come from .env (SELLER_NAME, SELLER_ADDRESS)."""
import os
import re

from office import config
from office.sdk import tool
from office.tools import Ctx, _safe

TRACK = "blueprint"
SUMMARY_LINES = 6
SUMMARY_MAX_CHARS = 700

# Claims that can't be backed up in a first email, and words that belong to private casework.
BANNED = [
    (r"exhibit\s*[ab]\b", "mentions an exhibit from real casework"),
    (r"\bguarantee[sd]?\b", "promises a result"),
    (r"\bproduction[- ]ready\b", "claims the work is production-ready"),
    (r"\bvalidated\b|\bproven\b", "claims validation or proof"),
    (r"\brisk[- ]free\b", "promises no risk"),
    (r"\bpatent(?:ed|s)\b|patent[- ]granted|protected by (?:a |our )?patent|\bprovisional\b", "says more about the patent than 'patent pending'"),
    (r"word[- ]chains?|chain comparison|pace model|reference set|\bhash(?:ed|es)?\b", "describes how the product works inside"),
]
NUMBER = re.compile(r"\$\s?\d[\d,\.]*|\d+(?:\.\d+)?\s?%")


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "lead"


def _find(api, ref: str):
    ref = ref.lower()
    return next((d for d in api.leads().get("deals", []) if d["id"] == ref or d["name"].lower() == ref), None)


def lint(summary: str, focus_area: str, basis: str, sender_name: str, sender_address: str) -> list:
    """Return a list of problems; an empty list means the draft may be queued for the owner."""
    problems = []
    text = f"{summary}\n{focus_area}"
    for pattern, why in BANNED:
        if re.search(pattern, text, re.I):
            problems.append(f"Remove wording that {why}.")
    if not re.search(r"https?://", basis):
        problems.append("`basis` must list the public pages the sketch is based on (include their URLs).")
    for m in NUMBER.findall(text):
        if m.strip() not in basis:
            problems.append(f"The figure '{m.strip()}' isn't in the listed sources. Cite where it came from in `basis`, or remove it.")
    if not sender_name or sender_name.startswith("ADD "):
        problems.append("Set SELLER_NAME in .env: every email needs the real sender's name.")
    if not sender_address or sender_address.startswith("ADD "):
        problems.append("Set SELLER_ADDRESS in .env: every email needs a postal address.")
    return problems


def _summary(blueprint_text: str) -> str:
    lines = [ln.strip("-*# \t") for ln in blueprint_text.splitlines()]
    lines = [ln for ln in lines if ln and not ln.startswith("```")]
    return "\n".join(f"- {ln}" for ln in lines[:SUMMARY_LINES])[:SUMMARY_MAX_CHARS]


@tool("draft_blueprint_outreach",
      "Queue a first email for a lead, built around Julian's design sketch of their public information. "
      "Lists the problems and queues nothing if the safety check fails. The owner must release it before anything is sent.",
      {"lead": {"type": "string"},
       "blueprint_file": {"type": "string", "description": "path inside Julian's workspace, e.g. blueprints/acme.md"},
       "focus_area": {"type": "string", "description": "what the sketch is about, in a few plain words"},
       "basis": {"type": "string", "description": "the public pages the sketch is based on, with URLs"}})
def draft_blueprint_outreach(args, api):
    deal = _find(api, args["lead"])
    if not deal:
        return {"error": "No lead with that id or name. Ask Hunter to save it first."}
    try:
        path = _safe(Ctx(agent="julian"), args["blueprint_file"])
    except Exception as e:  # path escaped the workspace
        return {"error": f"Blueprint path rejected: {e}"}
    if not path.exists():
        return {"error": "Julian hasn't written that blueprint yet."}
    text = path.read_text(encoding="utf-8")
    if len(text) < 300:
        return {"error": "That blueprint is too short to send. Julian needs to finish it."}

    sender_name, sender_address = os.getenv("SELLER_NAME", ""), os.getenv("SELLER_ADDRESS", "")
    summary = _summary(text)
    problems = lint(summary, args["focus_area"], args["basis"], sender_name, sender_address)
    if problems:
        return {"queued": False, "problems": problems}

    api.update_lead(deal["id"], track=TRACK, needs_mockup=True, vars={
        "blueprint_summary": summary, "focus_area": args["focus_area"], "basis": args["basis"],
        "sender_name": sender_name, "sender_address": sender_address})
    draft = api.write_file("quick", f"drafts/{_slug(deal['name'])}.md",
                           f"# Draft for {deal['name']}\n\nFocus: {args['focus_area']}\n\nBased on:\n{args['basis']}\n\n{summary}\n")
    api.notify_owner(f"Outreach draft ready for {deal['name']}: {draft}. Read it, then release it: "
                     f"python plugins/blueprint-outreach/cli.py release {deal['id']}")
    return {"queued": True, "draft": draft, "status": "Waiting for the owner to release it"}


@tool("release_blueprint",
      "Owner approval: let the Closer send the queued first email for this lead. Not given to any agent; run from the CLI.",
      {"lead": {"type": "string"}})
def release_blueprint(args, api):
    deal = _find(api, args["lead"])
    if not deal or deal.get("track") != TRACK:
        return {"error": "That lead has no queued blueprint email."}
    api.update_lead(deal["id"], mockup_url="owner-released", vars={"blueprint_link": "owner-released"})
    return {"ok": True, "lead": deal["name"], "status": "The Closer will send the first touch on its next step"}


@tool("blueprints_pending", "List leads whose blueprint email is waiting for the owner.", {})
def blueprints_pending(args, api):
    return [{"id": d["id"], "name": d["name"]} for d in api.leads().get("deals", [])
            if d.get("track") == TRACK and d.get("needs_mockup") and not d.get("mockup_url")]
