# -*- coding: utf-8 -*-
"""MVP-7: Phase 7 Publishing Scheduler focused tests.
NO NETWORK: sockets are blocked and channel transports are mocked.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tests.phase04.mvp4a_wordpress_draft_bridge_test import (  # noqa: E402
    ENV as WP_ENV,
    NETWORK,
    World,
    _block_sockets,
    require,
)
from tests.phase05.mvp5_wordpress_publishing_test import PublishFakeSender  # noqa: E402
from tests.phase06.mvp6a_facebook_integration_test import FB_ENV, FakeFacebookSender  # noqa: E402
from tests.phase06.mvp6b_instagram_integration_test import IG_ENV, FakeInstagramSender  # noqa: E402

ALL_ENV = {**WP_ENV, **FB_ENV, **IG_ENV}


def _expect_blocked(fn, expected_code, marker):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == expected_code, marker)
        return
    raise AssertionError(f"{marker}: expected ValueError({expected_code})")


def test_A_schedule_validation_and_cancel():
    from campaign_publishing_scheduler import CampaignPublishingScheduler

    w = World()
    try:
        sch = CampaignPublishingScheduler(w.base, w.ops, w.approvals, environ=ALL_ENV)
        _expect_blocked(
            lambda: sch.schedule_publish(w.cid, channel="TIKTOK", scheduled_at="2026-12-01T10:00:00+08:00"),
            "SCHEDULE_CHANNEL_INVALID",
            "MVP7_INVALID_CHANNEL_BLOCKED_PASS",
        )
        _expect_blocked(
            lambda: sch.schedule_publish(w.cid, channel="FACEBOOK", scheduled_at="not-a-date"),
            "SCHEDULE_TIME_INVALID",
            "MVP7_INVALID_TIME_BLOCKED_PASS",
        )
        job = sch.schedule_publish(w.cid, channel="FACEBOOK", scheduled_at="2026-12-01T10:00:00+08:00")
        require(job["status"] == "SCHEDULED" and job["channel"] == "FACEBOOK", "MVP7_SCHEDULE_CREATED_PASS")

        _expect_blocked(
            lambda: sch.schedule_publish(w.cid, channel="FACEBOOK", scheduled_at="2026-12-01T11:00:00+08:00"),
            "SCHEDULE_ALREADY_EXISTS",
            "MVP7_DUPLICATE_SCHEDULE_BLOCKED_PASS",
        )
        cancelled = sch.cancel_schedule(w.cid, job["schedule_id"], reason="CEO_PAUSED")
        require(cancelled["status"] == "CANCELLED" and cancelled["last_error"] == "CEO_PAUSED",
                "MVP7_SCHEDULE_CANCELLED_PASS")
    finally:
        w.close()


def test_B_run_due_schedules_across_channels():
    import facebook_graph_transport
    from campaign_publishing_scheduler import CampaignPublishingScheduler
    from campaign_wordpress_draft_bridge import CampaignWordPressDraftBridge

    w = World()
    w.sender = PublishFakeSender()
    fb_sender = FakeFacebookSender()
    try:
        # Prepare WP Draft first, then schedule WP + FB
        wp_bridge = w.bridge()
        wp_bridge.create_draft(w.cid)

        facebook_graph_transport.facebook_urllib_sender = fb_sender
        sch = CampaignPublishingScheduler(w.base, w.ops, w.approvals, environ=ALL_ENV)
        j_wp = sch.schedule_publish(w.cid, channel="WORDPRESS", scheduled_at="2026-11-26T10:00:00+08:00")
        j_fb = sch.schedule_publish(w.cid, channel="FACEBOOK", scheduled_at="2026-11-26T11:00:00+08:00")
        j_future = sch.schedule_publish(w.cid, channel="INSTAGRAM", scheduled_at="2099-01-01T09:00:00+08:00")

        run_res = sch.run_due_schedules(now="2026-11-26T12:00:00+08:00")
        require(run_res["processed"] == 2 and run_res["succeeded"] == 2 and run_res["failed"] == 0,
                "MVP7_DUE_SCHEDULES_EXECUTED_PASS")
        jobs = {j["schedule_id"]: j for j in sch.list_schedules(campaign_id=w.cid)}
        require(jobs[j_wp["schedule_id"]]["status"] == "SUCCEEDED", "MVP7_WP_SCHEDULE_SUCCEEDED_PASS")
        require(jobs[j_fb["schedule_id"]]["status"] == "SUCCEEDED", "MVP7_FB_SCHEDULE_SUCCEEDED_PASS")
        require(jobs[j_future["schedule_id"]]["status"] == "SCHEDULED", "MVP7_FUTURE_SCHEDULE_UNTOUCHED_PASS")
    finally:
        w.close()


def test_C_failure_handling_and_retry_safety():
    import facebook_graph_transport
    from campaign_publishing_scheduler import CampaignPublishingScheduler

    # 1) Retryable provider 429 (RATE_LIMIT) -> retryable=True -> manual retry succeeds
    class RateLimitFacebookSender(FakeFacebookSender):
        def __call__(self, **kw):
            return {"status_code": 429, "headers": {}, "body": b'{"error":{"code":4,"message":"Rate limit"}}'}

    w = World()
    try:
        facebook_graph_transport.facebook_urllib_sender = RateLimitFacebookSender()
        sch = CampaignPublishingScheduler(w.base, w.ops, w.approvals, environ=ALL_ENV)
        job = sch.schedule_publish(w.cid, channel="FACEBOOK", scheduled_at="2026-11-26T10:00:00+08:00")
        res1 = sch.run_due_schedules(now="2026-11-26T12:00:00+08:00")
        require(res1["failed"] == 1, "MVP7_PROVIDER_5XX_FAILED_PASS")
        failed_job = sch.list_schedules(campaign_id=w.cid)[0]
        require(failed_job["status"] == "FAILED" and failed_job["retryable"] is True,
                "MVP7_RETRYABLE_FLAGGED_PASS")

        facebook_graph_transport.facebook_urllib_sender = FakeFacebookSender(status=200)
        res2 = sch.retry_schedule(w.cid, job["schedule_id"])
        require(res2["ok"] is True, "MVP7_MANUAL_RETRY_SUCCEEDED_PASS")
        require(sch.list_schedules(campaign_id=w.cid)[0]["status"] == "SUCCEEDED",
                "MVP7_RETRY_STATE_SUCCEEDED_PASS")
    finally:
        w.close()

    # 2) Timeout / ambiguous outcome -> retryable=False -> retry forbidden
    w2 = World()
    try:
        facebook_graph_transport.facebook_urllib_sender = FakeFacebookSender(raise_exc=TimeoutError("FB_TIMEOUT"))
        sch2 = CampaignPublishingScheduler(w2.base, w2.ops, w2.approvals, environ=ALL_ENV)
        job2 = sch2.schedule_publish(w2.cid, channel="FACEBOOK", scheduled_at="2026-11-26T10:00:00+08:00")
        sch2.run_due_schedules(now="2026-11-26T12:00:00+08:00")
        failed2 = sch2.list_schedules(campaign_id=w2.cid)[0]
        require(failed2["status"] == "FAILED" and failed2["retryable"] is False,
                "MVP7_AMBIGUOUS_NOT_RETRYABLE_PASS")
        _expect_blocked(lambda: sch2.retry_schedule(w2.cid, job2["schedule_id"]), "SCHEDULE_RETRY_FORBIDDEN",
                        "MVP7_AMBIGUOUS_RETRY_FORBIDDEN_PASS")
    finally:
        w2.close()


def test_D_api_routes_and_ui_wiring():
    os.environ.setdefault("GEMINI_API_KEY", "dummy-not-real")
    import api
    import facebook_graph_transport

    w = World()
    fb_sender = FakeFacebookSender()
    facebook_graph_transport.facebook_urllib_sender = fb_sender
    saved_store = api.memory_store
    saved_env = {k: os.environ.get(k) for k in ALL_ENV}
    try:
        api.memory_store = w.base
        os.environ.update(ALL_ENV)
        client = api.app.test_client()

        c_res = client.post(f"/api/phase4a/campaigns/{w.cid}/schedules", json={
            "channel": "FACEBOOK",
            "scheduled_at": "2026-11-26T10:00:00+08:00",
        })
        require(c_res.status_code == 201 and c_res.get_json()["schedule"]["status"] == "SCHEDULED",
                "MVP7_ROUTE_CREATE_201_PASS")
        sid = c_res.get_json()["schedule"]["schedule_id"]

        l_res = client.get("/api/phase4a/schedules")
        require(l_res.status_code == 200 and l_res.get_json()["count"] == 1, "MVP7_ROUTE_LIST_200_PASS")

        r_res = client.post("/api/phase4a/schedules/run-due", json={"now": "2026-11-26T12:00:00+08:00"})
        require(r_res.status_code == 200 and r_res.get_json()["succeeded"] == 1, "MVP7_ROUTE_RUN_DUE_200_PASS")

        ops_res = client.get(f"/api/phase4a/campaigns/{w.cid}/operations")
        require(ops_res.status_code == 200 and ops_res.get_json()["operations"]["schedules"][0]["status"] == "SUCCEEDED",
                "MVP7_ROUTE_OPS_SNAPSHOT_PASS")

        anon = api.app.test_client(marketing_anonymous=True).get("/api/phase4a/schedules")
        require(anon.status_code == 401, "MVP7_ROUTE_REQUIRES_LOGIN_PASS")
        require(sid in l_res.get_data(as_text=True), "MVP7_ROUTE_SCHEDULE_ID_PRESENT_PASS")
    finally:
        api.memory_store = saved_store
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        w.close()

    html_text = (ROOT / "workspace.html").read_text(encoding="utf-8")
    js_text = (ROOT / "workspace.js").read_text(encoding="utf-8")
    require("campaign-schedules-list" in html_text and "runDuePublishingSchedules" in html_text,
            "MVP7_UI_HTML_WIRED_PASS")
    require("schedulePhase7Publish" in js_text and "/api/phase4a/schedules" in js_text,
            "MVP7_UI_JS_WIRED_PASS")


def test_Z_no_real_network():
    require(NETWORK == [], "MVP7_NO_REAL_NETWORK_PASS")


if __name__ == "__main__":
    _block_sockets()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
