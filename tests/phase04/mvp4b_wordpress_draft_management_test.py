# -*- coding: utf-8 -*-
"""MVP-4B: Phase 4-B WordPress Draft Management focused tests.
NO NETWORK: sockets are blocked and urllib sender is mocked. Reuses MVP-4A World/FakeSender.
"""
import contextlib
import io
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tests.phase04.mvp4a_wordpress_draft_bridge_test import (  # noqa: E402
    ENV,
    FACEBOOK_CALLS,
    NETWORK,
    SITE_ID,
    TOKEN,
    FakeSender,
    World,
    _block_sockets,
    require,
)


def test_A_draft_summary_and_admin_urls():
    w = World()
    try:
        bridge = w.bridge()
        before = bridge.draft_summary(w.cid, campaign=w.base.get_campaign(w.cid))
        require(before["state"] == "NOT_CREATED" and before["post_id"] is None and before["history"] == [],
                "MVP4B_NOT_CREATED_SUMMARY_PASS")

        res = bridge.create_draft(w.cid)
        require(res["ok"] is True, "MVP4B_DRAFT_CREATED_PASS")

        after = bridge.draft_summary(w.cid, campaign=w.base.get_campaign(w.cid))
        require(after["state"] == "CREATED", "MVP4B_CREATED_STATE_PASS")
        require(after["post_id"] == "4321", "MVP4B_CREATED_POST_ID_PASS")
        require(after["wordpress_status"] == "draft", "MVP4B_CREATED_WP_STATUS_PASS")
        require(after["title"] == "How to Choose a Condo Rental in BGC", "MVP4B_CREATED_TITLE_PASS")
        require(after["link"] == "https://example.wordpress.com/?p=4321", "MVP4B_CREATED_LINK_PASS")
        require(after["admin_url"] == f"https://wordpress.com/post/{SITE_ID}/4321", "MVP4B_ADMIN_URL_PASS")
        require(after["wp_admin_url"] == "https://example.wordpress.com/wp-admin/post.php?post=4321&action=edit",
                "MVP4B_WP_ADMIN_URL_PASS")
        require([h["event_type"] for h in after["history"]] == ["WORDPRESS_DRAFT_REQUESTED", "WORDPRESS_DRAFT_CREATED"],
                "MVP4B_HISTORY_EVENTS_PASS")
        require(TOKEN not in str(after), "MVP4B_SUMMARY_NO_SECRET_LEAK_PASS")
    finally:
        w.close()


def test_B_failed_draft_summary_and_list_drafts():
    w = World()
    try:
        w.sender = FakeSender(status=403)
        bridge = w.bridge()
        res = bridge.create_draft(w.cid)
        require(res["ok"] is False, "MVP4B_FAILED_RECORDED_PASS")

        summary = bridge.draft_summary(w.cid, campaign=w.base.get_campaign(w.cid))
        require(summary["state"] == "FAILED" and summary["last_error"] == res["error"] and bool(summary["last_error"]),
                "MVP4B_FAILED_SUMMARY_PASS")
        require([h["event_type"] for h in summary["history"]] == ["WORDPRESS_DRAFT_REQUESTED", "WORDPRESS_DRAFT_FAILED"],
                "MVP4B_FAILED_HISTORY_PASS")

        # Second campaign with no draft attempts should be excluded unless include_empty=True
        c2 = w.base.create_campaign({
            "campaign_id": "CMP-MVP4B-EMPTY",
            "title": "Empty Campaign",
            "objective": "o",
            "status": "DRAFT",
            "priority": "NORMAL",
            "owner_agent_id": "01",
            "created_by": "CEO",
            "start_at": "2026-10-01T09:00:00+08:00",
            "due_at": "2026-12-31T18:00:00+08:00",
            "metadata": {"phase": "4-A"},
        })
        drafts_only = bridge.list_drafts(limit=50)
        require(len(drafts_only) == 1 and drafts_only[0]["campaign_id"] == w.cid,
                "MVP4B_LIST_DRAFTS_EXCLUDES_EMPTY_PASS")
        all_campaigns = bridge.list_drafts(limit=50, include_empty=True)
        require(len(all_campaigns) == 2 and {d["campaign_id"] for d in all_campaigns} == {w.cid, c2["campaign_id"]},
                "MVP4B_LIST_DRAFTS_INCLUDE_EMPTY_PASS")
    finally:
        w.close()


def test_C_dashboard_snapshot_and_api_routes():
    os.environ.setdefault("GEMINI_API_KEY", "dummy-not-real")
    import api
    from campaign_dashboard_service import CampaignDashboardService

    w = World()
    saved_store, saved_env = api.memory_store, {k: os.environ.get(k) for k in ENV}
    try:
        api.memory_store = w.base
        os.environ.update(ENV)
        w.bridge()
        client = api.app.test_client()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            post_res = client.post(f"/api/phase4a/campaigns/{w.cid}/wordpress-draft", json={})
            detail_res = client.get(f"/api/phase4a/campaigns/{w.cid}/wordpress-draft")
            list_res = client.get("/api/phase4a/wordpress-drafts")
            ops_res = client.get(f"/api/phase4a/campaigns/{w.cid}/operations")
            anon_res = api.app.test_client(marketing_anonymous=True).get("/api/phase4a/wordpress-drafts")

        require(post_res.status_code == 201, "MVP4B_API_POST_CREATED_PASS")
        detail = detail_res.get_json()
        require(
            detail_res.status_code == 200
            and detail["created"]["post_id"] == "4321"
            and detail["draft"]["state"] == "CREATED"
            and detail["draft"]["admin_url"] == f"https://wordpress.com/post/{SITE_ID}/4321"
            and len(detail["history"]) == 2,
            "MVP4B_API_DETAIL_PASS",
        )
        lst = list_res.get_json()
        require(
            list_res.status_code == 200
            and lst["ok"] is True
            and lst["count"] == 1
            and lst["drafts"][0]["campaign_id"] == w.cid
            and lst["drafts"][0]["post_id"] == "4321",
            "MVP4B_API_LIST_PASS",
        )
        ops_json = ops_res.get_json()
        require(
            ops_res.status_code == 200
            and ops_json["operations"]["wordpress_draft"]["state"] == "CREATED"
            and ops_json["operations"]["wordpress_draft"]["post_id"] == "4321",
            "MVP4B_API_OPERATIONS_SNAPSHOT_PASS",
        )
        require(anon_res.status_code == 401, "MVP4B_API_LIST_REQUIRES_LOGIN_PASS")

        snap = CampaignDashboardService(w.base).build_phase4a_snapshot(w.cid, ops_store=w.ops)
        require(snap["wordpress_draft"]["post_id"] == "4321", "MVP4B_DASHBOARD_SERVICE_SNAPSHOT_PASS")

        bodies = detail_res.get_data(as_text=True) + list_res.get_data(as_text=True) + ops_res.get_data(as_text=True) + out.getvalue()
        require(TOKEN not in bodies, "MVP4B_API_NO_SECRET_LEAK_PASS")
    finally:
        api.memory_store = saved_store
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        w.close()


def test_D_ui_wiring_present():
    html_text = (ROOT / "workspace.html").read_text(encoding="utf-8")
    js_text = (ROOT / "workspace.js").read_text(encoding="utf-8")
    require("campaign-wordpress-drafts-list" in html_text, "MVP4B_UI_DRAFTS_CONTAINER_PASS")
    require("renderWordpressDraftsSection" in html_text, "MVP4B_UI_RENDER_FN_PASS")
    require("/api/phase4a/wordpress-drafts" in html_text and "/api/phase4a/wordpress-drafts" in js_text,
            "MVP4B_UI_LIST_ENDPOINT_WIRED_PASS")
    require("mvp2-wp-link" in html_text, "MVP4B_UI_STRIP_WP_LINK_PASS")


def test_Z_no_network_no_sns():
    require(NETWORK == [], "MVP4B_NO_REAL_NETWORK_PASS")
    require(FACEBOOK_CALLS == [], "MVP4B_FACEBOOK_SNS_CALLS_ZERO_PASS")


if __name__ == "__main__":
    _block_sockets()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
