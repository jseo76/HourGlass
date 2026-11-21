"""Load-time problem registry.

Anything that fails to load must land here, not in a log line. A print() to
stdout is invisible in production: eleven agent files were being skipped with a
warning nobody saw, and the engine quietly ran with 5 agents instead of 23.

So: record every failure with enough context to act on, expose it through the
health payload, and let the UI show a persistent banner. A silent failure is
worse than a loud one.
"""
from __future__ import annotations

import time

# severity -> how the UI should treat it
#   broken  the thing did not load and cannot be used
#   degraded  it loaded but something it needs is missing
#   warning  worth knowing, not blocking
PROBLEMS: list[dict] = []


def record(kind: str, name: str, error: object, severity: str = "broken", detail: str = "") -> dict:
    """Note a load failure. Idempotent per (kind, name) so a reload does not stack."""
    entry = {
        "kind": kind,            # agents.d | plugin | template | room | provider
        "name": name,
        "severity": severity,
        "error": str(error)[:500],
        "detail": detail[:500],
        "at": time.time(),
    }
    for i, p in enumerate(PROBLEMS):
        if p["kind"] == kind and p["name"] == name:
            PROBLEMS[i] = entry
            return entry
    PROBLEMS.append(entry)
    return entry


def clear(kind: str | None = None) -> None:
    """Drop recorded problems, optionally only one kind. Called when a reload starts."""
    global PROBLEMS
    if kind is None:
        PROBLEMS = []
    else:
        PROBLEMS = [p for p in PROBLEMS if p["kind"] != kind]


def all() -> list[dict]:
    return list(PROBLEMS)


def summary() -> dict:
    """Counts for the health payload."""
    counts: dict[str, int] = {}
    for p in PROBLEMS:
        counts[p["severity"]] = counts.get(p["severity"], 0) + 1
    return {
        "ok": not PROBLEMS,
        "count": len(PROBLEMS),
        "by_severity": counts,
        "items": all(),
    }