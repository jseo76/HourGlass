"""Export what worked (and what didn't) as training data for The Lab. Nothing secret leaves: The Lab scrubs
emails, phones and wallets again on import. Rows: {"agent","input","output","rating"|"outcome","rejected"?}"""
import json

from . import store


def export_training(path: str) -> int:
    rows = []
    for t in store.get("support", {}).get("tickets", []):
        ins = [h["in"] for h in t["history"] if "in" in h]
        outs = [h["out"] for h in t["history"] if "out" in h and h.get("macro") != "Acknowledge"]
        if ins and outs:
            rows.append({"agent": "support", "input": ins[0], "output": outs[0], "rating": t.get("rating") or 0,
                         "outcome": "resolved" if t["stage"] == "resolved" else t["stage"]})
    deals = store.get("closer", {}).get("deals", [])
    lost = {d["name"]: d for d in deals if d["stage"] == "lost"}
    for d in deals:
        outs = [h["out"] for h in d["history"] if "out" in h]
        if d["stage"] == "won" and outs:
            other = next(iter(lost.values()), None)
            rej = next((h["out"] for h in other["history"] if "out" in h), None) if other else None
            rows.append({"agent": "closer", "input": f"Lead: {d['name']} (score {d['score']}, value {d['value']})",
                         "output": outs[-1], "outcome": "won", **({"rejected": rej} if rej else {})})
    for c in store.get("campaigns", {}).get("items", []):
        if c["status"] == "live":
            rows.append({"agent": "marketing", "input": f"Write a {c['channel']} piece: {c['name']}", "output": c["body"],
                         "rating": 5 if c.get("metrics", {}).get("clicks", 0) > 100 else 3})
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return len(rows)
