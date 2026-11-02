import pytest

from office import library, outline
from office.ledger import Ledger
from office.limits import LimitExceeded, LimitGuard
from office.security import PasswordRequired, set_owner_password


def test_outline_roundtrip_and_advance():
    tree = outline.parse("A\n  A1\n    A1a\n  A2\nB")
    assert [n["id"] for n in tree] == ["1", "2"]
    assert outline.leaves(tree) == ["1.1.1", "1.2", "2"]
    ls = outline.advance(tree, outline.start(tree))
    assert ls["1.1.1"] == "done" and ls["1.2"] == "active"
    assert outline.dump(tree).splitlines()[2] == "    A1a"


def test_limits_and_password():
    set_owner_password("secret")
    g = LimitGuard("customer_finder")
    g.set_cap("searches_day", 2, "secret")
    g.use("searches_day"); g.use("searches_day")
    with pytest.raises(LimitExceeded):
        g.use("searches_day")
    with pytest.raises(PasswordRequired):
        g.bypass(24, "wrong")
    g.bypass(24, "secret")
    g.use("searches_day")


def test_sweep_needs_approval_over_limit(monkeypatch):
    from office import config
    monkeypatch.setattr(config, "TREASURY_WALLET", "0xabc")
    monkeypatch.setattr(config, "SWEEP_AUTO_APPROVE_USD", 100)
    set_owner_password("secret")
    led = Ledger()
    inv = led.create_invoice("Acme", 500, "closer")
    led.mark_paid(inv["id"])
    assert led.request_sweep()["status"] == "pending_approval"
    assert led.approve_sweep("secret")["status"] == "executed"


def test_template_fill():
    assert library.fill("Hi {first_name} at {business} {x}", {"first_name": "Maya", "business": "Lumen"}) == "Hi Maya at Lumen {x}"
