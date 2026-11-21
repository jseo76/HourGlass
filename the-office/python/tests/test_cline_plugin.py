"""Cline plugin: registration, Foundry bridge argv, and the workspace boundary."""
import os
import stat

import pytest

from office import agents, config, tools
from office.hub import Hub
from office.plugins import manager


@pytest.fixture
def plugdir(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "PLUGINS_DIR", tmp_path / "plugins")
    monkeypatch.setattr(config, "AGENTS_DIR", tmp_path / "agents.d")
    monkeypatch.setattr(config, "WORKSPACE", tmp_path / "workspace")
    (tmp_path / "plugins").mkdir()
    (tmp_path / "agents.d").mkdir()
    yield tmp_path
    manager.load(force=True)


def _enable_cline(plugdir):
    src = os.path.join(os.path.dirname(__file__), "..", "plugins", "cline")
    dst = plugdir / "plugins" / "cline"
    for rel in ("plugin.json", "main.py", os.path.join("agents", "cline.json")):
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(open(os.path.join(src, rel), encoding="utf-8").read(), encoding="utf-8")


def _fake_cline(tmp_path, payload_lines):
    """A stub 'cline' executable that records argv and env, then prints JSON lines."""
    argv_file = tmp_path / "argv.json"
    env_file = tmp_path / "env.txt"
    payload_file = tmp_path / "payload.txt"
    payload_file.write_text("\r\n".join(payload_lines) + "\r\n", encoding="ascii")
    if os.name == "nt":
        script = tmp_path / "cline.cmd"
        body = (
            "@echo off\r\n"
            + f'echo %* > "{argv_file}"\r\n'
            + f'echo OPENAI_BASE_URL=%OPENAI_BASE_URL% > "{env_file}"\r\n'
            + f'echo OPENAI_API_VERSION=%OPENAI_API_VERSION% >> "{env_file}"\r\n'
            + f'type "{payload_file}"\r\n'
        )
        script.write_text(body, encoding="ascii")
    else:
        script = tmp_path / "cline"
        body = (
            "#!/bin/sh\n"
            + f'printf "%s\\n" "$@" > "{argv_file}"\n'
            + f'printf "OPENAI_BASE_URL=%s\\n" "$OPENAI_BASE_URL" > "{env_file}"\n'
            + f'printf "OPENAI_API_VERSION=%s\\n" "$OPENAI_API_VERSION" >> "{env_file}"\n'
            + f'cat "{payload_file}"\n'
        )
        script.write_text(body, encoding="ascii")
        script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return script, argv_file, env_file


def test_cline_registers_tool_and_agent(plugdir):
    _enable_cline(plugdir)
    hub = Hub()
    manager.load(hub, force=True)
    assert "cline_run" in tools.TOOLS
    assert tools.TOOLS["cline_run"]["plugin"] == "cline"
    assert "cline" in agents.AGENTS
    assert agents.AGENTS["cline"].source == "cline"
    assert "product_builder" in agents.AGENTS


def test_foundry_bridge_argv(plugdir, tmp_path, monkeypatch):
    _enable_cline(plugdir)
    hub = Hub()
    manager.load(hub, force=True)
    monkeypatch.setenv("FOUNDRY_ENDPOINT", "https://my-foundry.openai.azure.com/openai/v1")
    monkeypatch.setenv("FOUNDRY_API_KEY", "secret-key")
    monkeypatch.setenv("FOUNDRY_API_VERSION", "2024-10-21")
    monkeypatch.setenv("OFFICE_MODEL", "gpt-6.1")
    monkeypatch.setenv("CLINE_STATE_DIR", str(tmp_path / "state"))
    for var in ("OPENAI_BASE_URL", "OPENAI_API_VERSION", "OPENAI_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    script, argv_file, env_file = _fake_cline(tmp_path, ['{"type":"run_result","text":"done"}'])
    monkeypatch.setenv("CLINE_BIN", str(script))

    out = tools.call("cline_run", {"task": "build it"}, tools.Ctx(agent="product_builder", hub=hub))
    assert out["ok"] and out["result"]["ok"] and out["result"]["result"] == "done"
    argv = argv_file.read_text(encoding="utf-8", errors="ignore")
    # Flags the CLI actually accepts on a run.
    assert "-P" in argv and "openai-compatible" in argv
    assert "-m" in argv and "gpt-6.1" in argv
    assert "build it" in argv
    # The endpoint travels in the environment: `cline run` has no --baseurl,
    # so asserting it in argv would encode an option that does not exist.
    envs = env_file.read_text(encoding="utf-8", errors="ignore")
    assert "my-foundry.openai.azure.com" in envs
    assert "2024-10-21" in envs


def test_cwd_clamped_inside_workspace(plugdir, tmp_path, monkeypatch):
    _enable_cline(plugdir)
    hub = Hub()
    manager.load(hub, force=True)
    script, argv_file, env_file = _fake_cline(tmp_path, ['{"type":"run_result","text":"ok"}'])
    monkeypatch.setenv("CLINE_BIN", str(script))
    monkeypatch.setenv("CLINE_STATE_DIR", str(tmp_path / "state"))

    out = tools.call("cline_run", {"task": "x", "cwd": "../../etc"}, tools.Ctx(agent="product_builder", hub=hub))
    assert out["ok"]
    root = (config.WORKSPACE / "product_builder").resolve()
    assert os.path.realpath(out["result"]["cwd"]) == str(root)


def test_missing_binary_reports_clearly(plugdir, monkeypatch):
    _enable_cline(plugdir)
    hub = Hub()
    manager.load(hub, force=True)
    monkeypatch.setenv("CLINE_BIN", "definitely-not-a-real-binary-xyz")
    out = tools.call("cline_run", {"task": "x"}, tools.Ctx(agent="product_builder", hub=hub))
    assert out["ok"] and out["result"]["ok"] is False
    assert "not found" in out["result"]["error"].lower()