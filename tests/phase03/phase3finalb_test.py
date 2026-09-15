# -*- coding: utf-8 -*-
import json
import tempfile
from pathlib import Path


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= True")


def expect_error(fn, expected):
    try:
        fn()
    except ValueError as exc:
        return str(exc) == expected
    return False


WP_META = {
    "channel": "WORDPRESS",
    "credential_type": "APP_PASSWORD_REF",
    "scopes": ["posts:write"],
    "expires_at": "2099-12-31T23:59:59+00:00",
    "rotation_status": "ACTIVE",
    "label": "production-main",
}
WP_REF = "credential-ref://wordpress/production-main"


class FakeTransport:
    def __init__(self, responses=None, error=None):
        self.calls = []
        self.responses = list(responses or [])
        self.error = error

    def request(self, method, url, *, headers=None, body=None):
        self.calls.append({
            "method": method,
            "url": url,
            "headers": dict(headers or {}),
            "body": body,
        })
        if self.error:
            raise ValueError(self.error)
        if self.responses:
            return self.responses.pop(0)
        return {"status_code": 200, "failure_class": "", "body": b"{}", "headers": {}}


class FakeSafety:
    def __init__(self, state="CANARY"):
        self.state = state

    def get_activation(self, channel):
        return {"channel": channel, "activation_state": self.state, "canary_targets": ["MRHOMES_WP"]}


def make_resolver():
    from credential_resolver import CredentialResolver
    from runtime_secret_provider import EnvSecretProvider
    env = {
        "WORDPRESS_USERNAME": "marketing-user",
        "WORDPRESS_APPLICATION_PASSWORD": "app-password-secret",
    }
    return CredentialResolver(secret_provider=EnvSecretProvider(environ=env))


def make_request(metadata=None):
    from src.foundations.publishing_contracts import sha256_json
    preview = {
        "adapter": "WORDPRESS",
        "target_ref": "MRHOMES_WP",
        "method": "POST",
        "resource": "/wp/v2/posts",
        "body": {
            "title": "[MRHOMES CANARY TEST] Phase 3-FINAL-B WordPress Draft",
            "content": "Controlled unpublished Draft test.",
            "status": "draft",
        },
        "asset_ids": [],
        "execute": False,
    }
    return {
        "request_id": "EXEC-" + "a" * 64,
        "execution_mode": "LIVE",
        "channel": "WORDPRESS",
        "job_id": "JOB-WP-LIVE",
        "campaign_id": "CMP-WP-LIVE",
        "content_id": "CONTENT-WP-LIVE",
        "content_version": 1,
        "content_hash": "b" * 64,
        "approval_id": "APPROVAL-WP-LIVE",
        "target_ref": "MRHOMES_WP",
        "preview_payload": preview,
        "preview_payload_hash": sha256_json(preview),
        "idempotency_key": "d" * 64,
        "publisher_agent_id": "10",
        "asset_snapshot": [],
        "credential_ref": "credential-ref://wordpress/***",
        "credential_context": {},
        "metadata": dict(metadata or {}),
    }


def response(status_code, payload=None, failure_class="", headers=None):
    body = json.dumps(payload or {}).encode("utf-8")
    return {
        "status_code": status_code,
        "failure_class": failure_class,
        "body": body,
        "headers": dict(headers or {}),
    }


def build_adapter(state="CANARY", transport=None):
    from wordpress_real_adapter import WordPressRealAdapter
    return WordPressRealAdapter(
        credential_resolver=make_resolver(),
        transport=transport or FakeTransport(),
        base_url="https://example.com/",
        safety_service=FakeSafety(state),
    )


def test_config_and_registry():
    env_text = Path(".env.example").read_text(encoding="utf-8")
    require("WORDPRESS_BASE_URL=" in env_text, "PHASE3FINALB_BASE_URL_ENV_PASS")
    require("WORDPRESS_USERNAME=" in env_text, "PHASE3FINALB_USERNAME_ENV_PASS")
    require("WORDPRESS_APPLICATION_PASSWORD=" in env_text, "PHASE3FINALB_APP_PASSWORD_ENV_PASS")
    require("WORDPRESS_POSTS_URL=" not in env_text, "PHASE3FINALB_FIXED_ENDPOINT_ENV_PASS")

    source = Path("wordpress_real_adapter.py").read_text(encoding="utf-8")
    require("os.getenv" not in source and "load_dotenv" not in source, "PHASE3FINALB_ADAPTER_NO_DIRECT_ENV_PASS")

    from publisher_adapter_registry import PublisherAdapterRegistry
    from wordpress_mock_publisher_adapter import WordPressMockPublisherAdapter
    registry = PublisherAdapterRegistry()
    registry.register(WordPressMockPublisherAdapter())
    registry.register(build_adapter())
    require(registry.resolve("WORDPRESS", "NO_NETWORK").adapter_id == "MOCK_WORDPRESS", "PHASE3FINALB_MOCK_REGISTRY_PASS")
    require(registry.resolve("WORDPRESS", "LIVE").adapter_id == "LIVE_WORDPRESS", "PHASE3FINALB_LIVE_REGISTRY_PASS")


def test_endpoints_and_health():
    transport = FakeTransport([response(200, {"id": 77, "name": "marketing-user"})])
    adapter = build_adapter(transport=transport)
    require(adapter.posts_url() == "https://example.com/wp-json/wp/v2/posts", "PHASE3FINALB_POSTS_URL_PASS")
    require(adapter.health_url() == "https://example.com/wp-json/wp/v2/users/me?context=edit", "PHASE3FINALB_HEALTH_URL_PASS")
    require(adapter.post_url(901) == "https://example.com/wp-json/wp/v2/posts/901", "PHASE3FINALB_POST_URL_PASS")
    require(expect_error(lambda: adapter.post_url(""), "WORDPRESS_POST_ID_REQUIRED"), "PHASE3FINALB_POST_ID_REQUIRED_PASS")

    health = adapter.health_check(WP_REF, WP_META)
    call = transport.calls[0]
    require(call["method"] == "GET" and call["url"].endswith("/wp-json/wp/v2/users/me?context=edit"), "PHASE3FINALB_HEALTH_NON_PUBLISHING_PASS")
    require(health["healthy"] is True and health["provider_user_id"] == "77", "PHASE3FINALB_HEALTH_SUCCESS_PASS")
    serialized = json.dumps(health, sort_keys=True)
    require("app-password-secret" not in serialized and "Authorization" not in serialized, "PHASE3FINALB_HEALTH_SECRET_SAFE_PASS")

    auth_transport = FakeTransport([response(401, {}, "AUTH_FAILURE")])
    auth_result = build_adapter(transport=auth_transport).health_check(WP_REF, WP_META)
    require(auth_result["healthy"] is False and auth_result["failure_class"] == "AUTH_FAILURE", "PHASE3FINALB_HEALTH_AUTH_FAILURE_PASS")


def test_canary_and_production_contracts():
    canary_transport = FakeTransport([response(201, {"id": 901, "link": "https://example.com/?p=901", "status": "draft", "date_gmt": "2026-08-16T05:00:00"}, headers={"X-Request-Id": "wp-req-1"})])
    adapter = build_adapter("CANARY", canary_transport)
    result = adapter.execute_live(make_request(), credential_ref=WP_REF, credential_metadata=WP_META)
    call = canary_transport.calls[0]
    payload = json.loads(call["body"].decode("utf-8"))
    require(call["method"] == "POST" and call["url"].endswith("/wp-json/wp/v2/posts"), "PHASE3FINALB_CANARY_ENDPOINT_PASS")
    require(payload["status"] == "draft", "PHASE3FINALB_CANARY_DRAFT_FORCED_PASS")
    require(result["status"] == "SUCCESS" and result["provider_reference"] == "901", "PHASE3FINALB_CANARY_POST_ID_PASS")
    require(result["permalink"] == "https://example.com/?p=901", "PHASE3FINALB_CANARY_PERMALINK_PASS")

    missing_id = build_adapter("CANARY", FakeTransport([response(201, {"status": "draft"})])).execute_live(make_request(), credential_ref=WP_REF, credential_metadata=WP_META)
    require(missing_id["status"] == "FAILED" and missing_id["safe_error_code"] == "WORDPRESS_POST_ID_REQUIRED", "PHASE3FINALB_CANARY_POST_ID_REQUIRED_PASS")

    prod_transport = FakeTransport([response(200, {"id": 901, "link": "https://example.com/approved-post/", "status": "publish"})])
    prod = build_adapter("PRODUCTION", prod_transport)
    prod_result = prod.execute_live(make_request({"canary_post_id": "901"}), credential_ref=WP_REF, credential_metadata=WP_META)
    prod_call = prod_transport.calls[0]
    prod_payload = json.loads(prod_call["body"].decode("utf-8"))
    require(prod_call["url"].endswith("/wp-json/wp/v2/posts/901") and prod_payload["status"] == "publish", "PHASE3FINALB_PRODUCTION_PROMOTE_ENDPOINT_PASS")
    require(prod_result["provider_reference"] == "901", "PHASE3FINALB_PRODUCTION_SAME_POST_ID_PASS")

    no_id_transport = FakeTransport()
    no_id_adapter = build_adapter("PRODUCTION", no_id_transport)
    require(
        expect_error(
            lambda: no_id_adapter.execute_live(make_request(), credential_ref=WP_REF, credential_metadata=WP_META),
            "WORDPRESS_CANARY_POST_ID_REQUIRED",
        ) and len(no_id_transport.calls) == 0,
        "PHASE3FINALB_PRODUCTION_REQUIRES_CANARY_PASS",
    )

    mismatch = build_adapter("PRODUCTION", FakeTransport([response(200, {"id": 902, "status": "publish"})])).execute_live(make_request({"canary_post_id": "901"}), credential_ref=WP_REF, credential_metadata=WP_META)
    require(mismatch["status"] == "FAILED" and mismatch["safe_error_code"] == "WORDPRESS_POST_ID_MISMATCH", "PHASE3FINALB_PRODUCTION_POST_ID_MISMATCH_PASS")


def test_failure_matrix_and_secret_safety():
    cases = [
        (401, "AUTH_FAILURE", False, "WORDPRESS_AUTH_FAILURE"),
        (403, "AUTH_FAILURE", False, "WORDPRESS_AUTH_FAILURE"),
        (429, "RATE_LIMITED", True, "WORDPRESS_RATE_LIMITED"),
        (400, "PROVIDER_REJECTED", False, "WORDPRESS_PROVIDER_REJECTED"),
        (404, "PROVIDER_REJECTED", False, "WORDPRESS_PROVIDER_REJECTED"),
        (409, "PROVIDER_REJECTED", False, "WORDPRESS_PROVIDER_REJECTED"),
        (422, "PROVIDER_REJECTED", False, "WORDPRESS_PROVIDER_REJECTED"),
        (503, "PROVIDER_FAILURE", True, "WORDPRESS_PROVIDER_FAILURE"),
    ]
    for status, failure_class, retryable, error_code in cases:
        result = build_adapter("CANARY", FakeTransport([response(status, {})])).execute_live(make_request(), credential_ref=WP_REF, credential_metadata=WP_META)
        require(result["failure_class"] == failure_class and result["retryable"] is retryable and result["safe_error_code"] == error_code, f"PHASE3FINALB_FAILURE_{status}_PASS")

    ambiguous = build_adapter("CANARY", FakeTransport(error="AMBIGUOUS_NETWORK")).execute_live(make_request(), credential_ref=WP_REF, credential_metadata=WP_META)
    require(ambiguous["failure_class"] == "AMBIGUOUS_NETWORK" and ambiguous["retryable"] is False, "PHASE3FINALB_AMBIGUOUS_NETWORK_PASS")

    serialized = json.dumps(ambiguous, sort_keys=True)
    require("app-password-secret" not in serialized and "Authorization" not in serialized and "raw_response" not in serialized, "PHASE3FINALB_RESULT_SECRET_SAFE_PASS")


def test_source_boundary():
    source = Path("wordpress_real_adapter.py").read_text(encoding="utf-8")
    require("/wp-json/wp/v2/media" not in source, "PHASE3FINALB_MEDIA_UPLOAD_EXCLUDED_PASS")
    require("requests" not in source and "httpx" not in source, "PHASE3FINALB_NO_REQUESTS_HTTPX_PASS")
    require("WORDPRESS_APPLICATION_PASSWORD" not in Path("workspace.js").read_text(encoding="utf-8"), "PHASE3FINALB_UI_SECRET_SAFE_PASS")
    lower = Path("workspace.js").read_text(encoding="utf-8").lower()
    require("force publish" not in lower and "publish now" not in lower and "retry now" not in lower, "PHASE3FINALB_UI_NO_BYPASS_PASS")



def test_integration_source_contracts():
    api_source = Path("api.py").read_text(encoding="utf-8")
    preflight_source = Path("live_preflight_service.py").read_text(encoding="utf-8")
    execution_source = Path("publishing_execution_service.py").read_text(encoding="utf-8")
    require("/api/publishing/providers/<channel>/credential-health" in api_source, "PHASE3FINALB_HEALTH_API_ROUTE_PASS")
    require("validate_configuration" in preflight_source, "PHASE3FINALB_PREFLIGHT_CONFIGURATION_GATE_PASS")
    require("check_live_credential_health" in execution_source, "PHASE3FINALB_EXECUTION_HEALTH_BRIDGE_PASS")

    from credential_resolver import CredentialResolver
    from runtime_secret_provider import EnvSecretProvider
    resolver = CredentialResolver(secret_provider=EnvSecretProvider(environ={
        "WORDPRESS_USERNAME": "marketing-user",
        "WORDPRESS_APPLICATION_PASSWORD": "fallback-app-password",
    }))
    resolved = resolver.resolve_wordpress(credential_ref=WP_REF, credential_metadata=WP_META)
    require(resolved["username"] == "marketing-user" and resolved["application_password"] == "fallback-app-password", "PHASE3FINALB_RUNTIME_CREDENTIAL_RESOLUTION_PASS")
    safe = json.dumps(resolved["safe_context"], sort_keys=True)
    require("fallback-app-password" not in safe, "PHASE3FINALB_RUNTIME_CREDENTIAL_CONTEXT_SAFE_PASS")


def test_full_live_canary_engine_and_evidence():
    from memory_store import MemoryStore
    from phase3finala_test import _seed
    from live_publishing_safety_service import LivePublishingSafetyService
    from credential_health_service import CredentialHealthService
    from credential_resolver import CredentialResolver
    from runtime_secret_provider import EnvSecretProvider
    from live_publish_confirm_service import LivePublishConfirmService
    from publisher_adapter_registry import PublisherAdapterRegistry
    from publishing_execution_service import PublishingExecutionService
    from live_preflight_service import LivePreflightService
    from publisher_execution_engine import PublisherExecutionEngine
    from publish_queue_service import PublishQueueService
    from delivery_receipt_service import DeliveryReceiptService
    from publish_state_service import PublishStateService
    from wordpress_real_adapter import WordPressRealAdapter

    with tempfile.TemporaryDirectory() as temp_dir:
        store = MemoryStore(str(Path(temp_dir) / "phase3finalb.db"))
        seeded = _seed(store, suffix="FINALB")
        job = seeded["job"]
        queue = PublishQueueService(store)

        safety_env = {
            "GLOBAL_LIVE_PUBLISHING_ENABLED": "true",
            "WORDPRESS_LIVE_ENABLED": "true",
            "WORDPRESS_CANARY_TARGETS": job["target_ref"],
        }
        safety = LivePublishingSafetyService(store, environ=safety_env)
        safety.set_activation(
            "WORDPRESS", "CANARY", promoted_by="CEO",
            canary_targets=[job["target_ref"]],
        )

        resolver = CredentialResolver(secret_provider=EnvSecretProvider(environ={
            "WORDPRESS_USERNAME": "marketing-user",
            "WORDPRESS_APPLICATION_PASSWORD": "runtime-only-app-password",
        }))
        health = CredentialHealthService(store, ttl_seconds=900)
        health.record_health(
            WP_REF, "WORDPRESS", "HEALTHY",
            checked_at="2026-08-16T00:00:00+00:00",
        )
        confirms = LivePublishConfirmService(store, ttl_seconds=600)
        confirm = confirms.create(
            queue_id=seeded["item"]["queue_id"],
            approved_by="CEO",
            now="2026-08-16T00:00:00+00:00",
        )

        transport = FakeTransport([response(201, {
            "id": 901,
            "link": "https://example.com/?p=901",
            "status": "draft",
            "date_gmt": "2026-08-16T00:01:30",
        }, headers={"X-Request-Id": "wp-finalb-901"})])
        adapter = WordPressRealAdapter(
            credential_resolver=resolver,
            transport=transport,
            base_url="https://example.com",
            safety_service=safety,
        )
        registry = PublisherAdapterRegistry()
        registry.register(adapter)
        execution = PublishingExecutionService(store, registry=registry)
        preflight = LivePreflightService(
            store,
            safety_service=safety,
            confirm_service=confirms,
            health_service=health,
            credential_resolver=resolver,
            execution_service=execution,
        )
        claim = queue.claim_next(worker_id="10", now="2026-08-16T00:01:00+00:00")
        engine = PublisherExecutionEngine(
            store,
            execution_service=execution,
            live_preflight_service=preflight,
            live_confirm_service=confirms,
        )
        result = engine.execute_claimed(
            claim["queue_id"], claim["claim_token"],
            credential_ref=WP_REF,
            credential_metadata=WP_META,
            execution_mode="LIVE",
            live_confirm_id=confirm["confirm_id"],
            now="2026-08-16T00:01:30+00:00",
        )
        require(result["ok"] is True and result["network_used"] is True, "PHASE3FINALB_ENGINE_CANARY_PASS")
        require(len(transport.calls) == 1, "PHASE3FINALB_ENGINE_SINGLE_NETWORK_CALL_PASS")
        payload = json.loads(transport.calls[0]["body"].decode("utf-8"))
        require(payload["status"] == "draft", "PHASE3FINALB_ENGINE_DRAFT_ONLY_PASS")

        receipt = DeliveryReceiptService(store).record_from_engine_result(result)
        state = PublishStateService(store).apply_receipt(receipt)
        require(receipt["provider_reference"] == "901" and receipt["delivery_status"] == "LIVE_CONFIRMED", "PHASE3FINALB_RECEIPT_POST_ID_PASS")
        require(receipt["permalink"] == "https://example.com/?p=901" and receipt["provider_request_id"] == "wp-finalb-901", "PHASE3FINALB_RECEIPT_SAFE_EVIDENCE_PASS")
        require(state["current_state"] == "LIVE_CONFIRMED", "PHASE3FINALB_LIVE_CONFIRMED_STATE_PASS")
        serialized = json.dumps({"result": result, "receipt": receipt, "state": state}, sort_keys=True, default=str)
        require("runtime-only-app-password" not in serialized and "Authorization" not in serialized, "PHASE3FINALB_ENGINE_SECRET_SAFE_PASS")

def main():
    test_config_and_registry()
    test_endpoints_and_health()
    test_canary_and_production_contracts()
    test_failure_matrix_and_secret_safety()
    test_source_boundary()
    test_integration_source_contracts()
    test_full_live_canary_engine_and_evidence()
    print("PHASE3FINAL_B_WORDPRESS_REAL_INTEGRATION_PASS = True")


if __name__ == "__main__":
    main()
