"""Example Python plugin. Copy this folder to start your own (or: python run.py plugin-new my-plugin)."""
from office.sdk import on, tool


@tool("word_count", "Count words and estimate reading time of a text.", {"text": {"type": "string"}})
def word_count(args, api):
    n = len(args["text"].split())
    return {"words": n, "reading_minutes": round(n / 230, 1)}


@tool("save_note", "Save a short note to the calling agent's workspace (notes/<name>.md).",
      {"name": {"type": "string"}, "text": {"type": "string"}})
def save_note(args, api):
    path = api.write_file(api.agent or "shared", f"notes/{args['name']}.md", args["text"])
    return {"saved": path}


@on("deal.won")
def celebrate(payload, api):
    api.notify_owner(f"Deal won: {payload.get('name')} ({payload.get('value', 0):.0f} USD)")


@on("limit.hit")
def limit_hit(payload, api):
    api.notify_owner(f"{payload['agent']} hit its {payload['kind']} cap ({payload['cap']}).")
