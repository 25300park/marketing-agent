# -*- coding: utf-8 -*-
"""MVP-4A: Phase 4-A campaign -> WordPress.com DRAFT bridge. NO NETWORK: the urllib sender is replaced and
sockets are blocked. Real CredentialResolver / policy / WordPressComRealAdapter / LiveHttpTransport are used."""
import contextlib
import io
import json
import os
import socket
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

TOKEN = "wpcom-test-token-DO-NOT-LEAK-7f3a9c"
SITE_ID = "250426648"
ARTICLE = ("# How to Choose a Condo Rental in BGC\n\nBonifacio Global City offers **many** options.\n\n"
           "## Check the lease\n\n- Read every clause\n- Ask about dues\n\nContact MRHOMES for help.")
ENV = {"PH22_WORDPRESS_SITE_ID": SITE_ID, "PH22_WORDPRESS_ACCESS_TOKEN": TOKEN,
       "GLOBAL_LIVE_PUBLISHING_ENABLED": "true", "WORDPRESS_LIVE_ENABLED": "true"}
NETWORK = []
FACEBOOK_CALLS = []


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, '= True')


def _block_sockets():
    def blocked(self, addr):
        NETWORK.append(str(addr)); raise OSError("NETWORK_BLOCKED_IN_TEST")
    socket.socket.connect = blocked
    import facebook_graph_transport
    facebook_graph_transport.facebook_urllib_sender = lambda **kw: FACEBOOK_CALLS.append(kw) or {"status_code": 500, "headers": {}, "body": b"{}"}


class FakeSender:
    """Stands in for wordpress_urllib_sender (same keyword contract)."""
    def __init__(self, status=201, wp_status="draft", post_id=4321, raise_exc=None):
        self.calls, self.status, self.wp_status, self.post_id, self.raise_exc = [], status, wp_status, post_id, raise_exc

    def __call__(self, *, method, url, headers, body, verify_tls, allow_redirects, connect_timeout, read_timeout,
                 retry_count, max_response_bytes):
        self.calls.append({"method": method, "url": url, "headers": dict(headers),
                           "json": json.loads(body.decode("utf-8")) if body else None})
        if self.raise_exc:
            raise self.raise_exc
        data = {"id": self.post_id, "status": self.wp_status, "link": f"https://example.wordpress.com/?p={self.post_id}",
                "title": {"raw": self.calls[-1]["json"]["title"]}} if self.status < 300 else {"code": "rest_forbidden"}
        return {"status_code": self.status, "headers": {"x-request-id": "req-1"}, "body": json.dumps(data).encode()}


class World:
    def __init__(self, *, qa="PASS", ceo=True, article=ARTICLE, agent04_status="DONE", activation=None, env=None):
        from memory_store import MemoryStore
        from campaign_operations_store import CampaignOperationsStore
        from campaign_approval_service import CampaignApprovalService
        self.td = tempfile.TemporaryDirectory()
        self.base = MemoryStore(os.path.join(self.td.name, "t.db"))
        self.ops = CampaignOperationsStore(self.base)
        self.approvals = CampaignApprovalService(self.ops)
        self.cid = "CMP-MVP4A"
        self.base.create_campaign({"campaign_id": self.cid, "title": "Fallback Campaign Title", "objective": "o",
                                   "status": "DRAFT", "priority": "NORMAL", "owner_agent_id": "01", "created_by": "CEO",
                                   "start_at": "2026-10-01T09:00:00+08:00", "due_at": "2026-12-31T18:00:00+08:00",
                                   "metadata": {"phase": "4-A"}})
        self.ops.initialize_campaign(self.cid, "goal", "hash-mvp4a")
        out04 = {"structured_result": {"response": article}} if article is not None else {}
        self.base.create_campaign_task({"task_id": "T-04", "campaign_id": self.cid, "title": "article",
                                        "assigned_agent_id": "04", "status": agent04_status, "output": out04})
        self.base.create_campaign_task({"task_id": "T-09", "campaign_id": self.cid, "title": "qa", "assigned_agent_id": "09",
                                        "depends_on": ["T-04"], "status": "DONE",
                                        "output": {"structured_result": {"decision": qa, "reason": "r"}}})
        self.ops.update_campaign_operation_status(self.cid, "WAITING_FINAL_APPROVAL")
        if ceo:
            self.approvals.approve_final_publish(self.cid, "CEO", "approved")
        if activation:
            from live_publishing_safety_service import LivePublishingSafetyService
            safety = LivePublishingSafetyService(self.base, environ={})
            safety.set_activation("WORDPRESS", "CANARY", promoted_by="CEO", canary_targets=["x"])
            if activation == "PRODUCTION":
                safety.set_activation("WORDPRESS", "PRODUCTION", promoted_by="CEO")
        self.sender = FakeSender()
        self.env = dict(ENV if env is None else env)

    def bridge(self):
        import wordpress_real_adapter
        from campaign_wordpress_draft_bridge import CampaignWordPressDraftBridge
        wordpress_real_adapter.wordpress_urllib_sender = self.sender     # adapter() imports it lazily
        return CampaignWordPressDraftBridge(self.base, self.ops, self.approvals, environ=self.env)

    def dump(self):
        return json.dumps(self.ops.list_audit_events(self.cid), ensure_ascii=False)

    def close(self):
        self.td.cleanup()


def _blocked(world, code, marker):
    calls_before = len(world.sender.calls)
    try:
        world.bridge().create_draft(world.cid)
    except ValueError as exc:
        require(str(exc) == code and len(world.sender.calls) == calls_before, marker)
        return
    raise AssertionError(marker + ' (not blocked)')


def test_A_happy_path_creates_one_draft():
    w = World()
    try:
        result = w.bridge().create_draft(w.cid)
        call = w.sender.calls[0]
        require(result["ok"] and len(w.sender.calls) == 1, 'MVP4A_QA_PASS_CEO_APPROVED_DRAFT_ALLOWED_PASS')
        require(call["method"] == "POST" and call["url"] == f"https://public-api.wordpress.com/wp/v2/sites/{SITE_ID}/posts",
                'MVP4A_WPCOM_POSTS_ENDPOINT_PASS')
        require(call["json"]["status"] == "draft", 'MVP4A_OUTGOING_STATUS_DRAFT_PASS')
        require(set(call["json"]) == {"title", "content", "status"} and "publish" not in json.dumps(call["json"]),
                'MVP4A_PUBLISH_NEVER_SENT_PASS')
        require(call["json"]["title"] == "How to Choose a Condo Rental in BGC", 'MVP4A_TITLE_FROM_ARTICLE_H1_PASS')
        content = call["json"]["content"]
        require("<h2>Check the lease</h2>" in content and "<li>Read every clause</li>" in content
                and "<strong>many</strong>" in content and "How to Choose" not in content, 'MVP4A_CONTENT_MAPPED_PASS')
        require(call["headers"]["Authorization"] == "Bearer " + TOKEN, 'MVP4A_OAUTH_BEARER_FROM_RESOLVER_PASS')
        receipt = result["receipt"]
        require(receipt["post_id"] == "4321" and receipt["wordpress_status"] == "draft" and receipt["delivery_mode"] == "DRAFT"
                and receipt["external_public_delivery"] == "NO" and receipt["agent04_task_id"] == "T-04",
                'MVP4A_RESULT_RECEIPT_PASS')
        stored = w.bridge().receipts(w.cid)
        require(stored["created"]["post_id"] == "4321" and stored["attempts"] == 1 and stored["unresolved"] == 0,
                'MVP4A_RECEIPT_PERSISTED_PASS')
        require(w.ops.get_campaign_operation(w.cid)["status"] == "WAITING_FINAL_APPROVAL"
                and w.ops.list_mock_receipts(w.cid) == [], 'MVP4A_CAMPAIGN_STATE_UNCHANGED_PASS')
        try:
            w.bridge().create_draft(w.cid)
            raise AssertionError('MVP4A_DUPLICATE_BLOCKED_PASS')
        except ValueError as exc:
            require(str(exc) == "WORDPRESS_DRAFT_ALREADY_EXISTS" and len(w.sender.calls) == 1, 'MVP4A_DUPLICATE_BLOCKED_PASS')
        require(TOKEN not in w.dump() and TOKEN not in json.dumps(result), 'MVP4A_NO_SECRET_IN_RECEIPTS_PASS')
    finally:
        w.close()


def test_B_gates_block_without_network():
    for kwargs, code, marker in (
        ({"qa": "REVISE"}, "WORDPRESS_DRAFT_QA_PASS_REQUIRED", 'MVP4A_QA_NOT_PASSED_BLOCKED_PASS'),
        ({"ceo": False}, "WORDPRESS_DRAFT_CEO_APPROVAL_REQUIRED", 'MVP4A_NO_CEO_APPROVAL_BLOCKED_PASS'),
        ({"article": None}, "WORDPRESS_DRAFT_AGENT04_OUTPUT_REQUIRED", 'MVP4A_NO_AGENT04_OUTPUT_BLOCKED_PASS'),
        ({"agent04_status": "IN_PROGRESS"}, "WORDPRESS_DRAFT_AGENT04_OUTPUT_REQUIRED", 'MVP4A_AGENT04_NOT_DONE_BLOCKED_PASS'),
        ({"env": {**ENV, "WORDPRESS_LIVE_ENABLED": "false"}}, "WORDPRESS_DRAFT_LIVE_DISABLED", 'MVP4A_LIVE_KILL_SWITCH_BLOCKS_PASS'),
    ):
        w = World(**kwargs)
        try:
            _blocked(w, code, marker)
        finally:
            w.close()
    w = World()
    try:
        w.ops.update_campaign_operation_status(w.cid, "CANCELLED")
        _blocked(w, "WORDPRESS_DRAFT_CAMPAIGN_NOT_READY", 'MVP4A_CANCELLED_CAMPAIGN_BLOCKED_PASS')
    finally:
        w.close()


def test_C_production_activation_still_draft_only():
    w = World(activation="PRODUCTION")
    try:
        result = w.bridge().create_draft(w.cid)
        require(result["ok"] and w.sender.calls[0]["json"]["status"] == "draft"
                and w.sender.calls[0]["url"].endswith("/posts"), 'MVP4A_PRODUCTION_ACTIVATION_STILL_DRAFT_PASS')
    finally:
        w.close()


def test_D_failures_never_auto_retry_and_ambiguity_blocks():
    w = World()
    try:
        w.sender = FakeSender(raise_exc=TimeoutError("WORDPRESS_TIMEOUT"))
        result = w.bridge().create_draft(w.cid)
        require(not result["ok"] and result["error"] == "WORDPRESS_AMBIGUOUS_NETWORK" and len(w.sender.calls) == 1,
                'MVP4A_TIMEOUT_SINGLE_ATTEMPT_PASS')
        _blocked(w, "WORDPRESS_DRAFT_OUTCOME_UNKNOWN", 'MVP4A_AMBIGUOUS_OUTCOME_BLOCKS_RERUN_PASS')
    finally:
        w.close()
    w = World()
    try:
        w.sender = FakeSender(status=403)
        result = w.bridge().create_draft(w.cid)
        require(not result["ok"] and result["error"] == "WORDPRESS_AUTH_FAILURE" and len(w.sender.calls) == 1,
                'MVP4A_AUTH_FAILURE_RECORDED_PASS')
        require(w.bridge().receipts(w.cid)["created"] is None, 'MVP4A_FAILED_NO_CREATED_RECEIPT_PASS')
    finally:
        w.close()
    w = World()
    try:
        w.sender = FakeSender(wp_status="publish")
        result = w.bridge().create_draft(w.cid)
        require(not result["ok"] and result["error"] == "WORDPRESS_NOT_DRAFT", 'MVP4A_NON_DRAFT_RESPONSE_FLAGGED_PASS')
        _blocked(w, "WORDPRESS_DRAFT_OUTCOME_UNKNOWN", 'MVP4A_NON_DRAFT_BLOCKS_RERUN_PASS')
    finally:
        w.close()
    w = World(env={k: v for k, v in ENV.items() if k != "PH22_WORDPRESS_ACCESS_TOKEN"})
    try:
        result = w.bridge().create_draft(w.cid)
        require(not result["ok"] and result["error"] == "WORDPRESS_CREDENTIAL_UNAVAILABLE" and w.sender.calls == [],
                'MVP4A_MISSING_CREDENTIAL_NO_CALL_PASS')
    finally:
        w.close()


def test_E_route_via_api():
    os.environ.setdefault("GEMINI_API_KEY", "dummy-not-real")
    import api
    from memory_store import MemoryStore
    w = World()
    saved_store, saved_env = api.memory_store, {k: os.environ.get(k) for k in ENV}
    try:
        api.memory_store = w.base
        os.environ.update(ENV)
        w.bridge()                                          # installs the fake sender
        client = api.app.test_client()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            r1 = client.post(f"/api/phase4a/campaigns/{w.cid}/wordpress-draft", json={})
            r2 = client.post(f"/api/phase4a/campaigns/{w.cid}/wordpress-draft", json={})
            g = client.get(f"/api/phase4a/campaigns/{w.cid}/wordpress-draft")
            anon = api.app.test_client(marketing_anonymous=True).post(f"/api/phase4a/campaigns/{w.cid}/wordpress-draft", json={})
        require(r1.status_code == 201 and r1.get_json()["receipt"]["wordpress_status"] == "draft", 'MVP4A_ROUTE_CREATES_DRAFT_201_PASS')
        require(r2.status_code == 409 and r2.get_json()["error"] == "WORDPRESS_DRAFT_ALREADY_EXISTS" and len(w.sender.calls) == 1,
                'MVP4A_ROUTE_DUPLICATE_409_PASS')
        require(g.status_code == 200 and g.get_json()["created"]["post_id"] == "4321", 'MVP4A_ROUTE_GET_RECEIPT_PASS')
        require(anon.status_code == 401 and len(w.sender.calls) == 1, 'MVP4A_ROUTE_REQUIRES_LOGIN_PASS')
        bodies = r1.get_data(as_text=True) + r2.get_data(as_text=True) + g.get_data(as_text=True) + out.getvalue()
        require(TOKEN not in bodies, 'MVP4A_ROUTE_NO_SECRET_LEAK_PASS')
    finally:
        api.memory_store = saved_store
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        w.close()


def test_Z_no_network_no_sns():
    require(NETWORK == [], 'MVP4A_NO_REAL_NETWORK_PASS')
    require(FACEBOOK_CALLS == [], 'MVP4A_FACEBOOK_SNS_CALLS_ZERO_PASS')


if __name__ == '__main__':
    _block_sockets()
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
