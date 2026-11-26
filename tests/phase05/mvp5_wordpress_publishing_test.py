# -*- coding: utf-8 -*-
"""MVP-5: Phase 5 WordPress Publishing focused tests.
NO NETWORK: sockets are blocked and urllib sender is mocked. Reuses MVP-4A World/FakeSender.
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


class PublishFakeSender(FakeSender):
    """Returns draft on /posts and publish (or custom status) on /posts/<id>."""
    def __init__(self, *, publish_status=200, publish_wp_status="publish", publish_post_id=4321,
                 publish_raise=None):
        super().__init__(status=201, wp_status="draft", post_id=4321)
        self.publish_status = publish_status
        self.publish_wp_status = publish_wp_status
        self.publish_post_id = publish_post_id
        self.publish_raise = publish_raise

    def __call__(self, *, method, url, headers, body, verify_tls, allow_redirects, connect_timeout, read_timeout,
                 retry_count, max_response_bytes):
        payload = json.loads(body.decode("utf-8")) if body else {}
        if url.endswith("/posts"):
            return super().__call__(
                method=method, url=url, headers=headers, body=body, verify_tls=verify_tls,
                allow_redirects=allow_redirects, connect_timeout=connect_timeout, read_timeout=read_timeout,
                retry_count=retry_count, max_response_bytes=max_response_bytes,
            )
        self.calls.append({"method": method, "url": url, "headers": dict(headers), "json": payload})
        if self.publish_raise:
            raise self.publish_raise
        data = (
            {
                "id": self.publish_post_id,
                "status": self.publish_wp_status,
                "link": f"https://example.wordpress.com/2026/11/26/bgc-condo-{self.publish_post_id}/",
                "date_gmt": "2026-11-26T13:50:00",
                "title": {"raw": "How to Choose a Condo Rental in BGC"},
            }
            if self.publish_status < 300
            else {"code": "rest_cannot_publish"}
        )
        return {"status_code": self.publish_status, "headers": {"x-request-id": "req-pub-1"},
                "body": json.dumps(data).encode()}


def _expect_blocked(fn, expected_code, marker):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == expected_code, marker)
        return
    raise AssertionError(f"{marker}: expected ValueError({expected_code})")


def test_A_publish_preconditions():
    w = World()
    try:
        _expect_blocked(lambda: w.bridge().publish_draft(w.cid), "WORDPRESS_PUBLISH_DRAFT_REQUIRED",
                        "MVP5_DRAFT_REQUIRED_BLOCKED_PASS")
    finally:
        w.close()

    for kwargs, code, marker in [
        ({"ceo": False}, "WORDPRESS_PUBLISH_CEO_APPROVAL_REQUIRED", "MVP5_NO_CEO_BLOCKED_PASS"),
        ({"qa": "REVISE"}, "WORDPRESS_PUBLISH_QA_PASS_REQUIRED", "MVP5_QA_NOT_PASS_BLOCKED_PASS"),
        ({"env": {**ENV, "WORDPRESS_LIVE_ENABLED": "false"}}, "WORDPRESS_PUBLISH_LIVE_DISABLED",
         "MVP5_LIVE_KILL_SWITCH_BLOCKED_PASS"),
    ]:
        w = World(**kwargs)
        try:
            _expect_blocked(lambda: w.bridge().publish_draft(w.cid), code, marker)
        finally:
            w.close()


def test_B_happy_path_publish_and_duplicate_blocked():
    w = World()
    try:
        w.sender = PublishFakeSender()
        bridge = w.bridge()
        d_res = bridge.create_draft(w.cid)
        require(d_res["ok"] is True, "MVP5_DRAFT_CREATED_PASS")

        p_res = bridge.publish_draft(w.cid)
        require(p_res["ok"] is True, "MVP5_PUBLISH_OK_PASS")
        require(len(w.sender.calls) == 2, "MVP5_TWO_CALLS_TOTAL_PASS")
        pub_call = w.sender.calls[1]
        require(pub_call["url"] == f"https://public-api.wordpress.com/wp/v2/sites/{SITE_ID}/posts/4321",
                "MVP5_POST_ID_ENDPOINT_PASS")
        require(pub_call["json"] == {"status": "publish"}, "MVP5_PAYLOAD_STATUS_PUBLISH_PASS")
        require(p_res["receipt"]["wordpress_status"] == "publish"
                and p_res["receipt"]["external_public_delivery"] == "YES"
                and p_res["receipt"]["published_at"] == "2026-11-26T13:50:00",
                "MVP5_RECEIPT_PERSISTED_PASS")
        require(w.ops.get_campaign_operation(w.cid)["status"] == "PUBLISHING", "MVP5_OP_STATUS_PUBLISHING_PASS")

        _expect_blocked(lambda: bridge.publish_draft(w.cid), "WORDPRESS_ALREADY_PUBLISHED",
                        "MVP5_DUPLICATE_PUBLISH_BLOCKED_PASS")
        require(len(w.sender.calls) == 2, "MVP5_DUPLICATE_NO_EXTRA_CALL_PASS")
        require(TOKEN not in w.dump(), "MVP5_NO_SECRET_IN_RECEIPTS_PASS")
    finally:
        w.close()


def test_C_ambiguous_and_failure_safety():
    # Timeout -> AMBIGUOUS_NETWORK -> blocks rerun
    w = World()
    try:
        w.sender = PublishFakeSender(publish_raise=ValueError("AMBIGUOUS_NETWORK"))
        bridge = w.bridge()
        bridge.create_draft(w.cid)
        r = bridge.publish_draft(w.cid)
        require(r["ok"] is False and r["error"] == "WORDPRESS_AMBIGUOUS_NETWORK", "MVP5_TIMEOUT_RECORDED_PASS")
        _expect_blocked(lambda: bridge.publish_draft(w.cid), "WORDPRESS_PUBLISH_OUTCOME_UNKNOWN",
                        "MVP5_AMBIGUOUS_BLOCKS_RERUN_PASS")
    finally:
        w.close()

    # Non-publish status returned -> blocks rerun
    w2 = World()
    try:
        w2.sender = PublishFakeSender(publish_wp_status="draft")
        bridge2 = w2.bridge()
        bridge2.create_draft(w2.cid)
        r2 = bridge2.publish_draft(w2.cid)
        require(r2["ok"] is False and r2["error"] == "WORDPRESS_NOT_PUBLISHED", "MVP5_NON_PUBLISH_FLAGGED_PASS")
        _expect_blocked(lambda: bridge2.publish_draft(w2.cid), "WORDPRESS_PUBLISH_OUTCOME_UNKNOWN",
                        "MVP5_NON_PUBLISH_BLOCKS_RERUN_PASS")
    finally:
        w2.close()


def test_D_api_routes_and_ui_wiring():
    os.environ.setdefault("GEMINI_API_KEY", "dummy-not-real")
    import api

    w = World()
    w.sender = PublishFakeSender()
    saved_store, saved_env = api.memory_store, {k: os.environ.get(k) for k in ENV}
    try:
        api.memory_store = w.base
        os.environ.update(ENV)
        w.bridge()
        client = api.app.test_client()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            d_res = client.post(f"/api/phase4a/campaigns/{w.cid}/wordpress-draft", json={})
            p1 = client.post(f"/api/phase4a/campaigns/{w.cid}/wordpress-publish", json={})
            p2 = client.post(f"/api/phase4a/campaigns/{w.cid}/wordpress-publish", json={})
            g_pub = client.get(f"/api/phase4a/campaigns/{w.cid}/wordpress-publish")
            g_list = client.get("/api/phase4a/wordpress-drafts")
            anon = api.app.test_client(marketing_anonymous=True).post(
                f"/api/phase4a/campaigns/{w.cid}/wordpress-publish", json={}
            )

        require(d_res.status_code == 201, "MVP5_ROUTE_DRAFT_201_PASS")
        require(p1.status_code == 200 and p1.get_json()["receipt"]["wordpress_status"] == "publish",
                "MVP5_ROUTE_PUBLISH_200_PASS")
        require(p2.status_code == 409 and p2.get_json()["error"] == "WORDPRESS_ALREADY_PUBLISHED",
                "MVP5_ROUTE_DUPLICATE_409_PASS")
        require(g_pub.status_code == 200 and g_pub.get_json()["publish"]["state"] == "PUBLISHED",
                "MVP5_ROUTE_GET_PUBLISH_PASS")
        require(g_list.status_code == 200 and g_list.get_json()["drafts"][0]["publish"]["state"] == "PUBLISHED",
                "MVP5_ROUTE_DRAFTS_LIST_INCLUDES_PUBLISH_PASS")
        require(anon.status_code == 401, "MVP5_ROUTE_REQUIRES_LOGIN_PASS")
        require(TOKEN not in (p1.get_data(as_text=True) + g_pub.get_data(as_text=True) + out.getvalue()),
                "MVP5_ROUTE_NO_SECRET_LEAK_PASS")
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
    require("publishWordpressDraft" in html_text and "/wordpress-publish" in html_text, "MVP5_UI_HTML_WIRED_PASS")
    require("publishPhase5WordpressDraft" in js_text and "/wordpress-publish" in js_text, "MVP5_UI_JS_WIRED_PASS")


def test_Z_no_network_no_sns():
    require(NETWORK == [], "MVP5_NO_REAL_NETWORK_PASS")
    require(FACEBOOK_CALLS == [], "MVP5_FACEBOOK_SNS_CALLS_ZERO_PASS")


if __name__ == "__main__":
    _block_sockets()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
