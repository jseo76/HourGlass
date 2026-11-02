import json
import sys

import pytest

from office import config, events, tools
from office.hub import Hub
from office.plugins import manager, scaffold
from office.security import PasswordRequired, set_owner_password


@pytest.fixture
def plugdir(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "PLUGINS_DIR", tmp_path / "plugins")
    monkeypatch.setattr(config, "AGENTS_DIR", tmp_path / "agents.d")
    (tmp_path / "plugins").mkdir()
    (tmp_path / "agents.d").mkdir()
    yield tmp_path
    manager.load(force=True)


def write(p, name, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text if isinstance(text, str) else json.dumps(text))


def test_python_plugin_tool_event_agent(plugdir):
    d = plugdir / "plugins" / "p1"
    write(d / "plugin.json", "", {"id": "p1", "permissions": ["notify"], "python": ["m"]})
    write(d / "m.py", "", "from office.sdk import tool, on\n"
          "HITS = []\n"
          "@tool('shout', 'upper', {'text': {'type': 'string'}})\n"
          "def shout(args, api):\n    return args['text'].upper()\n"
          "@on('deal.won')\n"
          "def won(payload, api):\n    HITS.append(payload['name'])\n")
    write(d / "agents" / "a.json", "", {"key": "shouter", "role": "shouts", "tools": ["shout"]})
    hub = Hub()
    manager.load(hub, force=True)
    assert tools.call("shout", {"text": "hi"}, tools.Ctx(agent="x", hub=hub)) == {"ok": True, "result": "HI"}
    from office import agents
    assert agents.AGENTS["shouter"].source == "p1"
    events.emit("deal.won", {"name": "Acme"})
    events.flush()
    assert sys.modules["office_plugin_p1_m"].HITS == ["Acme"]


def test_command_plugin_any_language_and_permissions(plugdir):
    d = plugdir / "plugins" / "cmd"
    write(d / "plugin.json", "", {"id": "cmd", "permissions": [],
        "tools": [{"name": "add", "description": "add", "parameters": {"type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}}},
                   "handler": {"command": ["{python}", "t.py"]}}]})
    write(d / "t.py", "", "import json,sys\nm=json.load(sys.stdin)\n"
          "print(json.dumps({'result': m['args']['a']+m['args']['b'], 'requests':[{'type':'notify_owner','text':'x'}]}))\n")
    hub = Hub()
    manager.load(hub, force=True)
    out = tools.call("add", {"a": 2, "b": 3}, tools.Ctx(agent="x", hub=hub))
    assert out["ok"] and out["result"]["result"] == 5
    assert "lacks permission 'notify'" in out["result"]["requests"][0]["error"]   # no 'notify' permission → refused


def test_sensitive_plugin_needs_password(plugdir):
    set_owner_password("pw")
    write(plugdir / "plugins" / "money" / "plugin.json", "", {"id": "money", "enabled": False, "permissions": ["billing"]})
    manager.load(force=True)
    with pytest.raises(PasswordRequired):
        manager.set_enabled("money", True, "wrong")
    manager.set_enabled("money", True, "pw")
    assert any(p["id"] == "money" and p["enabled"] for p in manager.info())


def test_agents_d_and_scaffold(plugdir):
    write(plugdir / "agents.d" / "x.json", "", {"key": "analyst", "role": "r", "tools": ["search_web"],
                                                "limits": {"searches_day": {"cap": 5, "period": "day"}}})
    for lang in ("python", "node", "http", "bash"):
        scaffold(f"demo-{lang}", lang)
    manager.load(force=True)
    from office import agents
    assert agents.AGENTS["analyst"].limited
    ids = {p["id"] for p in manager.info()}
    assert {"demo-python", "demo-node", "demo-http", "demo-bash"} <= ids
