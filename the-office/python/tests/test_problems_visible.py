"""Load failures must be visible, not swallowed.

Eleven agent files were once skipped with a print() nobody read, so the engine
quietly ran with 5 agents instead of 23. These tests pin the behaviour that
replaced it: every load failure lands in office.problems and surfaces through
/api/health.
"""
import json

import pytest

from office import agents, config, problems
from office.hub import Hub
from office.plugins import manager


@pytest.fixture(autouse=True)
def clean_state():
    problems.clear()
    yield
    problems.clear()
    manager.load(force=True)


@pytest.fixture
def plugdir(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "PLUGINS_DIR", tmp_path / "plugins")
    monkeypatch.setattr(config, "AGENTS_DIR", tmp_path / "agents.d")
    (tmp_path / "plugins").mkdir()
    (tmp_path / "agents.d").mkdir()
    return tmp_path


def test_problem_is_recorded_not_just_printed():
    problems.clear()
    problems.record("agents.d", "busted", "Expecting value: line 1 column 1")
    items = problems.all()
    assert len(items) == 1
    assert items[0]["kind"] == "agents.d"
    assert items[0]["name"] == "busted"
    assert "Expecting value" in items[0]["error"]
    assert items[0]["severity"] == "broken"


def test_record_is_idempotent_per_name():
    problems.clear()
    problems.record("plugin", "p1", "first failure")
    problems.record("plugin", "p1", "second failure")
    assert len(problems.all()) == 1
    assert "second failure" in problems.all()[0]["error"]


def test_summary_reports_not_ok_when_empty_is_ok():
    problems.clear()
    assert problems.summary()["ok"] is True
    problems.record("plugin", "x", "boom")
    summary = problems.summary()
    assert summary["ok"] is False
    assert summary["count"] == 1
    assert summary["by_severity"] == {"broken": 1}


def test_broken_agent_file_is_reported(plugdir):
    (plugdir / "agents.d" / "busted.json").write_text("{ not valid json", encoding="utf-8")
    manager.load(Hub(), force=True)

    hits = [p for p in problems.all() if p["kind"] == "agents.d" and p["name"] == "busted"]
    assert hits, f"broken agent file was not reported: {problems.all()}"
    assert hits[0]["severity"] == "broken"


def test_missing_declared_plugin_module_is_reported(plugdir):
    """plugin.json keeps listing a module after the file is deleted."""
    pdir = plugdir / "plugins" / "halfgone"
    pdir.mkdir(parents=True)
    (pdir / "plugin.json").write_text(json.dumps({
        "id": "halfgone",
        "name": "Half Gone",
        "permissions": [],
        "python": ["research"],
    }), encoding="utf-8")
    # research.py is deliberately absent.

    from office import store
    store.put("plugins", {"enabled": {"halfgone": True}})
    manager.load(Hub(), force=True)

    hits = [p for p in problems.all() if p["kind"] == "plugin" and p["name"] == "halfgone"]
    assert hits, f"missing declared module was not reported: {problems.all()}"
    assert "missing" in hits[0]["error"]


def test_health_endpoint_exposes_problems():
    from office import server

    problems.clear()
    problems.record("plugin", "x", "boom")
    payload = server.health()
    assert payload["ok"] is False
    # health also reports an "idle" item when no agent is working, so the total is not
    # fixed -- what matters is that the recorded problem is present and counted as a fault.
    assert payload["faults"] >= 1
    assert any(i["name"] == "x" for i in payload["items"])
    assert any(i["severity"] == "broken" for i in payload["items"])
    assert "rooms" in payload and "agents" in payload
    assert "state" in payload and "working" in payload


def test_state_includes_health():
    from office import server

    problems.clear()
    problems.record("plugin", "x", "boom")
    assert server.state()["health"]["ok"] is False


def test_health_does_not_claim_ok_while_the_office_is_idle():
    """The bug this endpoint had: it reported ok:true whenever everything had *loaded*, even
    with no agent working and no goal queued. The owner read that as "everything is fine"
    while the office was doing nothing."""
    from office import server
    from office import store

    problems.clear()
    saved = store.get("workspaces", {})
    store.put("workspaces", {})          # nothing queued, nothing running
    try:
        payload = server.health()
    finally:
        store.put("workspaces", saved)

    assert payload["state"] == "idle"
    assert payload["ok"] is False, "an idle office must not report ok"
    assert any(i["kind"] == "office" for i in payload["items"])