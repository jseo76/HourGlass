"""The Brain is a copy of the Opportunity Lab with no billing of its own and a hand-off to Roxy."""
import importlib.util
import json
import pathlib
import sys

import pytest

from office import config

HERE = pathlib.Path(__file__).resolve().parent
PLUG = HERE.parent / "plugins" / "the-brain"


def _helpers():
    spec = importlib.util.spec_from_file_location("lab_test_helpers", HERE / "test_opportunity_lab.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


H = _helpers()


@pytest.fixture
def brain(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "WORKSPACE", tmp_path)
    for k in [k for k in sys.modules if k.startswith("office_plugin_the_brain_")]:
        del sys.modules[k]
    mods = {}
    for name in ("research", "pipeline"):
        key = f"office_plugin_the_brain_{name}"
        spec = importlib.util.spec_from_file_location(key, PLUG / f"{name}.py")
        m = importlib.util.module_from_spec(spec)
        sys.modules[key] = m
        spec.loader.exec_module(m)
        mods[name] = m
    return mods


class Api:
    def __init__(self):
        self.files, self.notes = {}, []

    def write_file(self, agent, path, content):
        self.files[(agent, path)] = content
        return path

    def notify_owner(self, text):
        self.notes.append(text)


def test_the_brain_is_its_own_plugin_and_has_no_billing():
    manifest = json.loads((PLUG / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["id"] == "the-brain" and manifest["name"] == "The Brain"
    assert not (PLUG / "stripe_webhooks.py").exists()
    sell = (PLUG / "sell.py").read_text(encoding="utf-8")
    assert "create_payment_link" not in sell.split('"""')[2] and "api.stripe.com" not in sell


def test_the_original_opportunity_lab_is_untouched():
    original = json.loads((HERE.parent / "plugins" / "opportunity-lab" / "plugin.json").read_text(encoding="utf-8"))
    assert original["id"] == "opportunity-lab" and original["name"] == "Opportunity Lab"
    assert (HERE.parent / "plugins" / "opportunity-lab" / "stripe_webhooks.py").exists()


def test_an_idea_that_passes_the_skeptic_goes_to_roxy(brain):
    R, P = brain["research"], brain["pipeline"]
    H.load_pages(R)
    slug = R.save_opportunity({"report": json.dumps(H.good())}, H.Api())["slug"]
    api = Api()
    out = P.submit_review({"slug": slug, "verdict": "pass", "summary": "Survives: no free built-in found.",
                           "concerns": ["Microsoft could bundle it"], "checked_urls": list(H.PAGES)[:3]}, api)
    assert out["status"] == "reviewed"
    brief = api.files[("roxy", f"briefs/{slug}.md")]
    assert "Retiree Knowledge Capture" in brief and "Microsoft could bundle it" in brief and "PASS" in brief
    assert any("Roxy" in n for n in api.notes)


def test_a_killed_idea_is_not_sent_to_roxy(brain):
    R, P = brain["research"], brain["pipeline"]
    H.load_pages(R)
    slug = R.save_opportunity({"report": json.dumps(H.good())}, H.Api())["slug"]
    api = Api()
    out = P.submit_review({"slug": slug, "verdict": "kill", "summary": "Already free in Teams.",
                           "concerns": [], "checked_urls": list(H.PAGES)[:3]}, api)
    assert out["status"] == "killed" and not api.files and not api.notes


@pytest.mark.parametrize("url", ["http://169.254.169.254/metadata/identity/oauth2/token", "http://127.0.0.1:8000/api/agents",
                                 "http://localhost/", "http://10.0.0.4/", "http://192.168.1.1/", "http://100.108.95.89/",
                                 "http://[::1]/", "file:///etc/passwd", "ftp://example.com/x"])
def test_agents_cannot_open_internal_addresses(brain, url):
    with pytest.raises(ValueError):
        brain["research"]._get(url)
