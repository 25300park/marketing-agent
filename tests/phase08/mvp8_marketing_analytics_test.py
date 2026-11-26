# -*- coding: utf-8 -*-
"""MVP-8: Phase 8 Marketing Analytics focused tests."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tests.phase04.mvp4a_wordpress_draft_bridge_test import (  # noqa: E402
    NETWORK,
    World,
    _block_sockets,
    require,
)


def _expect_error(fn, expected_code, marker):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == expected_code, marker)
        return
    raise AssertionError(f"{marker}: expected ValueError({expected_code})")


def test_A_record_and_aggregate_metrics():
    from campaign_analytics_service import CampaignAnalyticsService

    w = World()
    try:
        svc = CampaignAnalyticsService(w.base, w.ops)
        _expect_error(
            lambda: svc.record_metrics(w.cid, channel="TIKTOK", views=10),
            "ANALYTICS_CHANNEL_INVALID",
            "MVP8_INVALID_CHANNEL_BLOCKED_PASS",
        )
        _expect_error(
            lambda: svc.record_metrics(w.cid, channel="WORDPRESS", views=-5),
            "ANALYTICS_INVALID_VIEWS",
            "MVP8_NEGATIVE_METRIC_BLOCKED_PASS",
        )

        svc.record_metrics(w.cid, channel="WORDPRESS", views=1000, reactions=40, clicks=120, traffic=90)
        svc.record_metrics(w.cid, channel="FACEBOOK", views=500, reactions=60, clicks=30, traffic=20)
        svc.record_metrics(w.cid, channel="INSTAGRAM", views=500, reactions=100, clicks=50, traffic=40)

        snap = svc.campaign_analytics(w.cid, campaign=w.base.get_campaign(w.cid))
        require(snap["totals"]["views"] == 2000 and snap["totals"]["reactions"] == 200, "MVP8_TOTALS_VIEWS_REACTIONS_PASS")
        require(snap["totals"]["clicks"] == 200 and snap["totals"]["traffic"] == 150, "MVP8_TOTALS_CLICKS_TRAFFIC_PASS")
        require(snap["totals"]["ctr"] == 0.1 and snap["totals"]["engagement_rate"] == 0.1
                and snap["totals"]["conversion_rate"] == 0.75, "MVP8_RATES_CALCULATED_PASS")
        require(snap["by_channel"]["WORDPRESS"]["ctr"] == 0.12, "MVP8_CHANNEL_CTR_PASS")

        ov = svc.overview()
        require(ov["campaigns_with_analytics"] == 1 and ov["totals"]["views"] == 2000, "MVP8_OVERVIEW_PASS")
    finally:
        w.close()


def test_B_api_routes_and_ui_wiring():
    os.environ.setdefault("GEMINI_API_KEY", "dummy-not-real")
    import api

    w = World()
    saved_store = api.memory_store
    try:
        api.memory_store = w.base
        client = api.app.test_client()

        p_res = client.post(f"/api/phase4a/campaigns/{w.cid}/analytics", json={
            "channel": "FACEBOOK",
            "views": 400,
            "reactions": 50,
            "clicks": 40,
            "traffic": 25,
        })
        require(p_res.status_code == 201 and p_res.get_json()["ok"] is True, "MVP8_ROUTE_RECORD_201_PASS")

        g_res = client.get(f"/api/phase4a/campaigns/{w.cid}/analytics")
        require(g_res.status_code == 200 and g_res.get_json()["analytics"]["totals"]["traffic"] == 25,
                "MVP8_ROUTE_CAMPAIGN_GET_PASS")

        ov_res = client.get("/api/phase4a/analytics")
        require(ov_res.status_code == 200 and ov_res.get_json()["totals"]["views"] == 400,
                "MVP8_ROUTE_OVERVIEW_PASS")

        ops_res = client.get(f"/api/phase4a/campaigns/{w.cid}/operations")
        require(ops_res.status_code == 200 and ops_res.get_json()["operations"]["analytics"]["totals"]["clicks"] == 40,
                "MVP8_ROUTE_OPS_SNAPSHOT_PASS")

        anon = api.app.test_client(marketing_anonymous=True).get("/api/phase4a/analytics")
        require(anon.status_code == 401, "MVP8_ROUTE_REQUIRES_LOGIN_PASS")
    finally:
        api.memory_store = saved_store
        w.close()

    html_text = (ROOT / "workspace.html").read_text(encoding="utf-8")
    js_text = (ROOT / "workspace.js").read_text(encoding="utf-8")
    require("campaign-analytics-list" in html_text and "recordCampaignAnalytics" in html_text,
            "MVP8_UI_HTML_WIRED_PASS")
    require("loadPhase8AnalyticsOverview" in js_text and "/api/phase4a/analytics" in js_text,
            "MVP8_UI_JS_WIRED_PASS")


def test_Z_no_real_network():
    require(NETWORK == [], "MVP8_NO_REAL_NETWORK_PASS")


if __name__ == "__main__":
    _block_sockets()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
