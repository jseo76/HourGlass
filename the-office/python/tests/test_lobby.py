import time

import pytest

from office import config
from office.hub import Hub
from office.limits import LimitExceeded, LimitGuard
from office.retention import Retention
from office.security import PasswordRequired, set_owner_password
from office.support import SupportDesk


def test_triage_rules():
    assert SupportDesk.triage("How do I add a location?")[0] == "howto"
    assert SupportDesk.triage("Widget not showing on mobile")[0] == "bug"
    tag, _, amt = SupportDesk.triage("please refund $49")
    assert (tag, amt) == ("refund", 49.0)
    assert SupportDesk.triage("I will contact my lawyer")[0] == "legal"
    assert SupportDesk.triage("site is down, urgent")[1] == "high"


def test_support_refund_flow():
    set_owner_password("pw")
    hub = Hub()
    small = hub.desk.open_ticket("A", "Al B", "refund $20 please", "a@x.com")
    big = hub.desk.open_ticket("B", "Bo C", "refund $500 please", "b@x.com")
    for _ in range(6):
        hub.desk.step()
    snap = {t["id"]: t for t in hub.desk.snapshot()["tickets"]}
    assert snap[small["id"]]["stage"] == "replied"
    assert snap[big["id"]]["escalated"]
    with pytest.raises(PasswordRequired):
        hub.desk.approve_refund(big["id"], "nope")
    assert hub.desk.approve_refund(big["id"], "pw")["stage"] == "replied"


def test_cancel_goes_to_retention():
    hub = Hub()
    hub.desk.open_ticket("Cancel Co", "Cy D", "I want to cancel", "cy@x.com")
    for _ in range(4):
        hub.desk.step()
    assert any(a["name"] == "Cancel Co" for a in hub.retention.snapshot()["actions"])


def test_campaign_ads_approval_and_caps():
    set_owner_password("pw")
    hub = Hub()
    c = hub.campaigns.create("Ads test", "social", "t", "b")
    assert hub.campaigns.request_ads(c["id"], config.AD_AUTO_APPROVE_USD + 100)["ad"]["status"] == "pending"
    assert hub.campaigns.approve_ads(c["id"], "pw")["ad"]["status"] == "live"
    LimitGuard("marketing").set_cap("posts_day", 1, "pw")
    hub.campaigns.publish(hub.campaigns.create("p1", "blog", "t", "b")["id"])
    with pytest.raises(LimitExceeded):
        hub.campaigns.publish(hub.campaigns.create("p2", "blog", "t", "b")["id"])


def test_retention_scoring_and_winback():
    r = Retention()
    now = time.time()
    a = r.upsert_account("x1", "Idle Inc", "Ida I", "i@x.com", "monthly", 30, now - 20 * 86400, 0, 3)
    assert Retention.score(a) >= 60
    r.cancelled("x1")
    d = r._d()
    d["accounts"]["x1"]["cancelled_at"] = now - 2 * 86400
    r._w(d)
    act = None
    for _ in range(5):
        act = r.step()
        if act and act["account"] == "x1":
            break
    assert act and act["when"] == "Win-back 1"


def test_watchdog_and_tick():
    hub = Hub()
    assert isinstance(hub.tick(), list)
    assert "Morning briefing" in hub.watchdog.briefing()
