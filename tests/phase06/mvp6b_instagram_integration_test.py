# -*- coding: utf-8 -*-
"""MVP-6B: Phase 6B Instagram integration focused tests.
NO NETWORK: sockets are blocked and transport is mocked.
"""
import contextlib
import io
import json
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

IG_TOKEN = "ig-user-token-DO-NOT-LEAK-3c8a2f"
IG_ACCOUNT_ID = "17841400001234567"
MEDIA_URL = "https://cdn.rbs-homes.com/campaigns/bgc-condo-2026.jpg"
IG_ENV = {
    "GLOBAL_LIVE_PUBLISHING_ENABLED": "true",
    "INSTAGRAM_LIVE_ENABLED": "true",
    "MARKETING_INSTAGRAM_ACCOUNT_ID": IG_ACCOUNT_ID,
    "MRHOMES_CRED_INSTAGRAM_ACCOUNT_PUBLISHER_PRIMARY": IG_TOKEN,
    "MARKETING_INSTAGRAM_TOKEN_EXPIRES_AT": "2099-12-31T23:59:59+00:00",
    "MARKETING_INSTAGRAM_DEFAULT_MEDIA_URL": MEDIA_URL,
}


class FakeInstagramSender:
    def __init__(self, *, media_status=200, publish_status=200, raise_on_publish=None):
        self.calls = []
        self.media_status = media_status
        self.publish_status = publish_status
        self.raise_on_publish = raise_on_publish

    def __call__(self, *, method, url, headers, body, verify_tls, allow_redirects, connect_timeout, read_timeout,
                 retry_count, max_response_bytes):
        payload = json.loads((body or b"{}").decode("utf-8"))
        self.calls.append({"method": method, "url": url, "headers": dict(headers), "json": payload})
        if url.endswith("/media"):
            data = {"id": "ig-creation-9001"} if self.media_status < 300 else {"error": {"message": "bad media"}}
            return {"status_code": self.media_status, "headers": {}, "body": json.dumps(data).encode()}
        if self.raise_on_publish:
            raise self.raise_on_publish
        data = {"id": "ig-media-7777"} if self.publish_status < 300 else {"error": {"message": "publish failed"}}
        return {"status_code": self.publish_status, "headers": {}, "body": json.dumps(data).encode()}


def _ig_bridge(w, sender, *, env=None):
    import facebook_graph_transport
    from campaign_instagram_bridge import CampaignInstagramBridge

    facebook_graph_transport.facebook_urllib_sender = sender
    return CampaignInstagramBridge(w.base, w.ops, w.approvals, environ=dict(IG_ENV if env is None else env))


def _expect_blocked(fn, expected_code, marker):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == expected_code, marker)
        return
    raise AssertionError(f"{marker}: expected ValueError({expected_code})")


def test_A_instagram_preconditions():
    sender = FakeInstagramSender()
    for kwargs, env, media, code, marker in [
        ({"ceo": False}, IG_ENV, None, "INSTAGRAM_PUBLISH_CEO_APPROVAL_REQUIRED", "MVP6B_NO_CEO_BLOCKED_PASS"),
        ({"qa": "REVISE"}, IG_ENV, None, "INSTAGRAM_PUBLISH_QA_PASS_REQUIRED", "MVP6B_QA_NOT_PASS_BLOCKED_PASS"),
        ({}, {**IG_ENV, "INSTAGRAM_LIVE_ENABLED": "false"}, None, "INSTAGRAM_PUBLISH_LIVE_DISABLED",
         "MVP6B_KILL_SWITCH_BLOCKED_PASS"),
        ({}, {**IG_ENV, "MARKETING_INSTAGRAM_ACCOUNT_ID": ""}, None, "INSTAGRAM_ACCOUNT_ID_REQUIRED",
         "MVP6B_ACCOUNT_ID_REQUIRED_PASS"),
        ({}, {**IG_ENV, "MARKETING_INSTAGRAM_DEFAULT_MEDIA_URL": ""}, None, "INSTAGRAM_MEDIA_URL_REQUIRED",
         "MVP6B_MEDIA_URL_REQUIRED_PASS"),
        ({}, IG_ENV, "http://insecure.example.com/a.jpg", "INSTAGRAM_MEDIA_URL_INVALID",
         "MVP6B_NON_HTTPS_MEDIA_BLOCKED_PASS"),
    ]:
        w = World(**kwargs)
        try:
            _expect_blocked(lambda: _ig_bridge(w, sender, env=env).publish_post(w.cid, media_url=media), code, marker)
        finally:
            w.close()
    require(len(sender.calls) == 0, "MVP6B_PRECONDITIONS_NO_CALLS_PASS")


def test_B_happy_path_two_step_media_and_duplicate_blocked():
    w = World()
    sender = FakeInstagramSender()
    try:
        bridge = _ig_bridge(w, sender)
        res = bridge.publish_post(w.cid)
        require(res["ok"] is True, "MVP6B_PUBLISH_OK_PASS")
        require(len(sender.calls) == 2, "MVP6B_TWO_STEP_CALLS_PASS")
        require(sender.calls[0]["url"].endswith(f"/{IG_ACCOUNT_ID}/media"), "MVP6B_MEDIA_CONTAINER_URL_PASS")
        require(sender.calls[0]["json"]["image_url"] == MEDIA_URL, "MVP6B_MEDIA_IMAGE_URL_PASS")
        require("#MRHOMES" in sender.calls[0]["json"]["caption"], "MVP6B_CAPTION_FORMATTED_PASS")
        require(sender.calls[1]["url"].endswith(f"/{IG_ACCOUNT_ID}/media_publish"), "MVP6B_MEDIA_PUBLISH_URL_PASS")
        require(sender.calls[1]["json"] == {"creation_id": "ig-creation-9001"}, "MVP6B_CREATION_ID_PASSED_PASS")
        require(res["receipt"]["provider_reference"] == "ig-media-7777", "MVP6B_RECEIPT_MEDIA_ID_PASS")
        require(w.ops.get_campaign_operation(w.cid)["status"] == "PUBLISHING", "MVP6B_OP_STATUS_PUBLISHING_PASS")

        _expect_blocked(lambda: bridge.publish_post(w.cid), "INSTAGRAM_ALREADY_PUBLISHED",
                        "MVP6B_DUPLICATE_BLOCKED_PASS")
        require(len(sender.calls) == 2, "MVP6B_DUPLICATE_NO_EXTRA_CALL_PASS")
        require(IG_TOKEN not in w.dump(), "MVP6B_NO_SECRET_IN_RECEIPTS_PASS")
    finally:
        w.close()


def test_C_timeout_blocks_rerun_and_400_fails_cleanly():
    w = World()
    try:
        bridge = _ig_bridge(w, FakeInstagramSender(raise_on_publish=TimeoutError("IG_TIMEOUT")))
        r = bridge.publish_post(w.cid)
        require(r["ok"] is False and r["receipt"]["retryable"] is True, "MVP6B_TIMEOUT_RECORDED_PASS")
        _expect_blocked(lambda: bridge.publish_post(w.cid), "INSTAGRAM_PUBLISH_OUTCOME_UNKNOWN",
                        "MVP6B_TIMEOUT_BLOCKS_RERUN_PASS")
    finally:
        w.close()

    w2 = World()
    try:
        bridge2 = _ig_bridge(w2, FakeInstagramSender(media_status=400))
        r2 = bridge2.publish_post(w2.cid)
        require(r2["ok"] is False and bridge2.instagram_summary(w2.cid)["state"] == "FAILED",
                "MVP6B_CLIENT_ERROR_FAILED_STATE_PASS")
    finally:
        w2.close()


def test_D_api_routes_and_ui_wiring():
    os.environ.setdefault("GEMINI_API_KEY", "dummy-not-real")
    import api

    w = World()
    sender = FakeInstagramSender()
    saved_store = api.memory_store
    saved_env = {k: os.environ.get(k) for k in IG_ENV}
    try:
        api.memory_store = w.base
        os.environ.update(IG_ENV)
        _ig_bridge(w, sender)
        client = api.app.test_client()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            p1 = client.post(f"/api/phase4a/campaigns/{w.cid}/instagram-publish", json={"media_url": MEDIA_URL})
            p2 = client.post(f"/api/phase4a/campaigns/{w.cid}/instagram-publish", json={"media_url": MEDIA_URL})
            g_pub = client.get(f"/api/phase4a/campaigns/{w.cid}/instagram-publish")
            g_list = client.get("/api/phase4a/instagram-posts")
            ops_res = client.get(f"/api/phase4a/campaigns/{w.cid}/operations")
            anon = api.app.test_client(marketing_anonymous=True).post(
                f"/api/phase4a/campaigns/{w.cid}/instagram-publish", json={}
            )

        require(p1.status_code == 200 and p1.get_json()["receipt"]["provider_reference"] == "ig-media-7777",
                "MVP6B_ROUTE_PUBLISH_200_PASS")
        require(p2.status_code == 409 and p2.get_json()["error"] == "INSTAGRAM_ALREADY_PUBLISHED",
                "MVP6B_ROUTE_DUPLICATE_409_PASS")
        require(g_pub.status_code == 200 and g_pub.get_json()["instagram"]["state"] == "PUBLISHED",
                "MVP6B_ROUTE_GET_PUBLISH_PASS")
        require(g_list.status_code == 200 and g_list.get_json()["count"] == 1, "MVP6B_ROUTE_LIST_PASS")
        require(ops_res.status_code == 200 and ops_res.get_json()["operations"]["instagram"]["state"] == "PUBLISHED",
                "MVP6B_ROUTE_OPS_SNAPSHOT_PASS")
        require(anon.status_code == 401, "MVP6B_ROUTE_REQUIRES_LOGIN_PASS")
        require(IG_TOKEN not in (p1.get_data(as_text=True) + g_pub.get_data(as_text=True) + out.getvalue()),
                "MVP6B_ROUTE_NO_SECRET_LEAK_PASS")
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
    require("campaign-instagram-posts-list" in html_text and "publishInstagramPost" in html_text,
            "MVP6B_UI_HTML_WIRED_PASS")
    require("publishPhase6bInstagramPost" in js_text and "/api/phase4a/instagram-posts" in js_text,
            "MVP6B_UI_JS_WIRED_PASS")


def test_Z_no_real_network():
    require(NETWORK == [], "MVP6B_NO_REAL_NETWORK_PASS")


if __name__ == "__main__":
    _block_sockets()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
