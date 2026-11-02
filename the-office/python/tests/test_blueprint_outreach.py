from office import config, events, tools
from office.hub import Hub
from office.plugins import manager

SOURCES = "https://example.com/about, https://example.com/careers"
BLUEPRINT = ("# Proposed intake pipeline\n"
             "- Collect incoming requests in one queue\n"
             "- Route each request by type to the right team\n"
             "- Keep an audit log of every handoff\n" + "Details of the design go here. " * 20)


def _setup(monkeypatch, name, blueprint=BLUEPRINT):
    monkeypatch.setattr(config, "DRY_RUN", True)
    monkeypatch.setenv("SELLER_NAME", "Pat Example")
    monkeypatch.setenv("SELLER_ADDRESS", "1 Example St, Springfield")
    hub = Hub()
    manager.load(hub, force=True)
    julian = tools._safe(tools.Ctx(agent="julian"), "blueprints/acme.md")
    julian.parent.mkdir(parents=True, exist_ok=True)
    julian.write_text(blueprint, encoding="utf-8")
    lead = hub.closer.add_lead(name, "Ada Lovelace", "ada@example.com", value=5000, score=90)
    return hub, tools.Ctx(agent="quick", hub=hub), lead["id"]


def _draft(ctx, lead, focus="request routing", basis=SOURCES):
    return tools.call("draft_blueprint_outreach",
                      {"lead": lead, "blueprint_file": "blueprints/acme.md", "focus_area": focus, "basis": basis}, ctx)


def test_unsupported_number_blocks_the_draft(monkeypatch):
    hub, ctx, lead = _setup(monkeypatch, "Acme Numbers")
    out = _draft(ctx, lead, focus="cutting operational drag by 35%")
    events.flush()
    assert out["ok"] and out["result"]["queued"] is False
    assert any("35%" in p for p in out["result"]["problems"])


def test_missing_sources_and_banned_claims_block_the_draft(monkeypatch):
    hub, ctx, lead = _setup(monkeypatch, "Acme Claims")
    out = _draft(ctx, lead, focus="a production-ready system, see Exhibit A", basis="our research")
    problems = " ".join(out["result"]["problems"])
    assert "URLs" in problems and "production-ready" in problems and "exhibit" in problems


def test_patent_wording_and_method_details_are_blocked(monkeypatch):
    hub, ctx, lead = _setup(monkeypatch, "Acme Patent")
    bad = _draft(ctx, lead, focus="our patented word-chain method")
    problems = " ".join(bad["result"]["problems"])
    assert "patent" in problems and "inside" in problems
    ok = _draft(ctx, lead, focus="request routing, patent pending")
    assert ok["result"]["queued"] is True


def test_nothing_sends_until_the_owner_releases(monkeypatch):
    hub, ctx, lead = _setup(monkeypatch, "Acme Release")
    out = _draft(ctx, lead)
    events.flush()
    assert out["result"]["queued"] is True, out
    for _ in range(5):
        hub.closer.step()
    deal = next(d for d in hub.closer.snapshot()["deals"] if d["id"] == lead)
    assert deal["stage"] == "new" and not deal["history"]          # held for the owner

    tools.call("release_blueprint", {"lead": lead}, ctx)
    for _ in range(10):
        hub.closer.step()
    deal = next(d for d in hub.closer.snapshot()["deals"] if d["id"] == lead)
    assert deal["stage"] == "contacted"
    sent = deal["history"][0]["out"]
    assert "Pat Example" in sent and "1 Example St" in sent        # sender + postal address
    assert "no thanks" in sent                                      # opt-out
    assert "https://example.com/about" in sent                      # sources are shown
