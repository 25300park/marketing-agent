# -*- coding: utf-8 -*-
"""MVP-6A: Phase 6A Facebook Page integration focused tests.
NO NETWORK: sockets are blocked and facebook_urllib_sender is mocked.
"""
import contextlib
import io
import json
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tests.phase04.mvp4a_wordpress_draft_bridge_test import (  # noqa: E402
    NETWORK,
    World,
    _block_sockets,
    require,
)

FB_TOKEN = "fb-page-token-DO-NOT-LEAK-9b4e1a"
FB_PAGE_ID = "987654321012345"
FB_ENV = {
    "GLOBAL_LIVE_PUBLISHING_ENABLED": "true",
    "FACEBOOK_LIVE_ENABLED": "true",
    "MARKETING_FACEBOOK_PAGE_ID": FB_PAGE_ID,
    "MRHOMES_CRED_FACEBOOK_PAGE_PUBLISHER_PRIMARY": FB_TOKEN,
    "MARKETING_FACEBOOK_TOKEN_EXPIRES_AT": "2099-12-31T23:59:59+00:00",
}


class FakeFacebookSender:
    def __init__(self, *, status=200, post_id=f"{FB_PAGE_ID}_112233", raise_exc=None):
        self.calls = []
        self.status = status
        self.post_id = post_id
        self.raise_exc = raise_exc

    def __call__(self, *, method, url, headers, body, verify_tls, allow_redirects, connect_timeout, read_timeout,
                 retry_count, max_response_bytes):
        parsed = parse_qs((body or b"").decode("utf-8"))
        self.calls.append({"method": method, "url": url, "headers": dict(headers), "form": parsed})
        if self.raise_exc:
            raise self.raise_exc
        data = {"id": self.post_id} if self.status < 300 else {"error": {"code": 190, "message": "Invalid OAuth"}}
        return {"status_code": self.status, "headers": {"x-fb-trace-id": "trace-1"}, "body": json.dumps(data).encode()}


def _fb_bridge(w, sender, *, env=None):
    import facebook_graph_transport
    from campaign_facebook_bridge import CampaignFacebookBridge

    facebook_graph_transport.facebook_urllib_sender = sender
    return CampaignFacebookBridge(w.base, w.ops, w.approvals, environ=dict(FB_ENV if env is None else env))


def _expect_blocked(fn, expected_code, marker):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == expected_code, marker)
        return
    raise AssertionError(f"{marker}: expected ValueError({expected_code})")


def test_A_facebook_preconditions():
    sender = FakeFacebookSender()
    for kwargs, env, code, marker in [
        ({"ceo": False}, FB_ENV, "FACEBOOK_PUBLISH_CEO_APPROVAL_REQUIRED", "MVP6A_NO_CEO_BLOCKED_PASS"),
        ({"qa": "REVISE"}, FB_ENV, "FACEBOOK_PUBLISH_QA_PASS_REQUIRED", "MVP6A_QA_NOT_PASS_BLOCKED_PASS"),
        ({}, {**FB_ENV, "FACEBOOK_LIVE_ENABLED": "false"}, "FACEBOOK_PUBLISH_LIVE_DISABLED",
         "MVP6A_KILL_SWITCH_BLOCKED_PASS"),
        ({}, {**FB_ENV, "MARKETING_FACEBOOK_PAGE_ID": ""}, "FACEBOOK_PAGE_ID_REQUIRED",
         "MVP6A_PAGE_ID_REQUIRED_BLOCKED_PASS"),
    ]:
        w = World(**kwargs)
        try:
            _expect_blocked(lambda: _fb_bridge(w, sender, env=env).publish_page_post(w.cid), code, marker)
        finally:
            w.close()
    require(len(sender.calls) == 0, "MVP6A_PRECONDITIONS_NO_CALLS_PASS")


def test_B_happy_path_and_duplicate_blocked():
    w = World()
    sender = FakeFacebookSender()
    try:
        bridge = _fb_bridge(w, sender)
        res = bridge.publish_page_post(w.cid)
        require(res["ok"] is True, "MVP6A_PUBLISH_OK_PASS")
        require(len(sender.calls) == 1, "MVP6A_SINGLE_GRAPH_CALL_PASS")
        call = sender.calls[0]
        require(f"/{FB_PAGE_ID}/feed" in call["url"], "MVP6A_GRAPH_FEED_URL_PASS")
        require("published" not in call["form"], "MVP6A_PUBLISHED_FLAG_POPPED_PASS")
        require(res["receipt"]["post_id"] == f"{FB_PAGE_ID}_112233", "MVP6A_RECEIPT_POST_ID_PASS")
        require(res["receipt"]["link"] == f"https://www.facebook.com/{FB_PAGE_ID}_112233", "MVP6A_RECEIPT_LINK_PASS")
        require(w.ops.get_campaign_operation(w.cid)["status"] == "PUBLISHING", "MVP6A_OP_STATUS_PUBLISHING_PASS")

        _expect_blocked(lambda: bridge.publish_page_post(w.cid), "FACEBOOK_ALREADY_PUBLISHED",
                        "MVP6A_DUPLICATE_BLOCKED_PASS")
        require(len(sender.calls) == 1, "MVP6A_DUPLICATE_NO_EXTRA_CALL_PASS")
        require(FB_TOKEN not in w.dump(), "MVP6A_NO_SECRET_IN_RECEIPTS_PASS")
    finally:
        w.close()


def test_C_timeout_and_auth_failure():
    w = World()
    try:
        bridge = _fb_bridge(w, FakeFacebookSender(raise_exc=TimeoutError("FACEBOOK_TIMEOUT")))
        r = bridge.publish_page_post(w.cid)
        require(r["ok"] is False and r["receipt"]["failure_class"] == "AMBIGUOUS_NETWORK",
                "MVP6A_TIMEOUT_RECORDED_PASS")
        _expect_blocked(lambda: bridge.publish_page_post(w.cid), "FACEBOOK_PUBLISH_OUTCOME_UNKNOWN",
                        "MVP6A_TIMEOUT_BLOCKS_RERUN_PASS")
    finally:
        w.close()

    w2 = World()
    try:
        bridge2 = _fb_bridge(w2, FakeFacebookSender(status=401))
        r2 = bridge2.publish_page_post(w2.cid)
        require(r2["ok"] is False and r2["error"] == "AUTHORIZATION_INVALID", "MVP6A_AUTH_FAIL_RECORDED_PASS")
        require(bridge2.facebook_summary(w2.cid)["state"] == "FAILED", "MVP6A_FAILED_SUMMARY_STATE_PASS")
    finally:
        w2.close()


def test_D_api_routes_and_ui_wiring():
    os.environ.setdefault("GEMINI_API_KEY", "dummy-not-real")
    import api

    w = World()
    sender = FakeFacebookSender()
    saved_store = api.memory_store
    saved_env = {k: os.environ.get(k) for k in FB_ENV}
    try:
        api.memory_store = w.base
        os.environ.update(FB_ENV)
        _fb_bridge(w, sender)
        client = api.app.test_client()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            p1 = client.post(f"/api/phase4a/campaigns/{w.cid}/facebook-publish", json={})
            p2 = client.post(f"/api/phase4a/campaigns/{w.cid}/facebook-publish", json={})
            g_pub = client.get(f"/api/phase4a/campaigns/{w.cid}/facebook-publish")
            g_list = client.get("/api/phase4a/facebook-posts")
            ops_res = client.get(f"/api/phase4a/campaigns/{w.cid}/operations")
            anon = api.app.test_client(marketing_anonymous=True).post(
                f"/api/phase4a/campaigns/{w.cid}/facebook-publish", json={}
            )

        require(p1.status_code == 200 and p1.get_json()["receipt"]["post_id"] == f"{FB_PAGE_ID}_112233",
                "MVP6A_ROUTE_PUBLISH_200_PASS")
        require(p2.status_code == 409 and p2.get_json()["error"] == "FACEBOOK_ALREADY_PUBLISHED",
                "MVP6A_ROUTE_DUPLICATE_409_PASS")
        require(g_pub.status_code == 200 and g_pub.get_json()["facebook"]["state"] == "PUBLISHED",
                "MVP6A_ROUTE_GET_PUBLISH_PASS")
        require(g_list.status_code == 200 and g_list.get_json()["count"] == 1, "MVP6A_ROUTE_LIST_PASS")
        require(ops_res.status_code == 200 and ops_res.get_json()["operations"]["facebook"]["state"] == "PUBLISHED",
                "MVP6A_ROUTE_OPS_SNAPSHOT_PASS")
        require(anon.status_code == 401, "MVP6A_ROUTE_REQUIRES_LOGIN_PASS")
        require(FB_TOKEN not in (p1.get_data(as_text=True) + g_pub.get_data(as_text=True) + out.getvalue()),
                "MVP6A_ROUTE_NO_SECRET_LEAK_PASS")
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
    require("campaign-facebook-posts-list" in html_text and "publishFacebookPost" in html_text,
            "MVP6A_UI_HTML_WIRED_PASS")
    require("publishPhase6aFacebookPost" in js_text and "/api/phase4a/facebook-posts" in js_text,
            "MVP6A_UI_JS_WIRED_PASS")


def test_Z_no_real_network():
    require(NETWORK == [], "MVP6A_NO_REAL_NETWORK_PASS")


if __name__ == "__main__":
    _block_sockets()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
