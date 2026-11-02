from office import config, events, tools
from office.hub import Hub
from office.plugins import manager


def test_redesign_flow(monkeypatch):
    monkeypatch.setattr(config, "DRY_RUN", True)
    hub = Hub()
    manager.load(hub, force=True)
    ctx = tools.Ctx(agent="redesign_scout", hub=hub)
    out = tools.call("find_redesign_leads", {"niche": "dentists", "city": "Austin, TX", "limit": 5}, ctx)
    assert out["ok"], out
    saved = out["result"]["saved"]
    events.flush()
    assert saved, out
    lead = saved[0]["id"]
    for _ in range(5):
        hub.closer.step()
    deal = next(d for d in hub.closer.snapshot()["deals"] if d["id"] == lead)
    assert deal["stage"] == "new"          # no mockup yet → no email
    tools.call("attach_mockup", {"lead": lead, "url": "https://figma.com/x"}, ctx)
    for _ in range(10):
        hub.closer.step()
    deal = next(d for d in hub.closer.snapshot()["deals"] if d["id"] == lead)
    assert deal["stage"] == "contacted"
    assert "figma.com/x" in deal["history"][0]["out"]
