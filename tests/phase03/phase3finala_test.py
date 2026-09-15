# -*- coding: utf-8 -*-
"""Phase 3-FINAL-A live publishing safety foundation acceptance tests."""

import os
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


def test_registry_contracts():
    from publisher_adapter import PublisherAdapter
    from publisher_adapter_registry import PublisherAdapterRegistry
    from mock_publisher_adapter import MockPublisherAdapter
    from src.foundations.live_publishing_contracts import EXECUTION_MODE_LIVE

    registry = PublisherAdapterRegistry()
    registry.register(MockPublisherAdapter("GENERIC"))
    require(
        registry.resolve("GENERIC", "NO_NETWORK") is not None,
        "PHASE3FINALA_REGISTRY_NO_NETWORK_PASS",
    )

    class FakeLiveAdapter(PublisherAdapter):
        channel = "WORDPRESS"
        adapter_id = "fake-live-wordpress"
        execution_mode = EXECUTION_MODE_LIVE
        def capabilities(self):
            return {"execution_mode": "LIVE", "channel": self.channel, "adapter_id": self.adapter_id}
        def execute(self, request):
            raise AssertionError("not called")

    registry.register(FakeLiveAdapter())
    require(
        registry.resolve("WORDPRESS", "LIVE").adapter_id == "fake-live-wordpress",
        "PHASE3FINALA_REGISTRY_LIVE_PASS",
    )

    class GenericLive(FakeLiveAdapter):
        channel = "GENERIC"

    require(
        expect_error(lambda: registry.register(GenericLive()), "LIVE_GENERIC_FORBIDDEN"),
        "PHASE3FINALA_GENERIC_LIVE_BLOCK_PASS",
    )


def test_live_schema():
    from memory_store import MemoryStore
    with tempfile.TemporaryDirectory() as temp_dir:
        db = Path(temp_dir) / "phase3finala.db"
        store = MemoryStore(str(db))
        conn = store._connect()
        try:
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            for name in {
                "marketing_live_publish_confirms",
                "marketing_provider_activation",
                "marketing_credential_health",
                "marketing_publish_reconciliations",
            }:
                require(name in tables, "PHASE3FINALA_SCHEMA_" + name.upper() + "_PASS")
            cols = {r[1] for r in conn.execute("PRAGMA table_info(marketing_delivery_receipts)").fetchall()}
            for col in {"execution_mode","provider_request_id","provider_http_status","published_at","permalink","failure_class","safe_error_code","safe_error_message"}:
                require(col in cols, "PHASE3FINALA_RECEIPT_COLUMN_" + col.upper() + "_PASS")
        finally:
            conn.close()




def test_initialize_closes_its_connection():
    from memory_store import MemoryStore
    with tempfile.TemporaryDirectory() as temp_dir:
        db = Path(temp_dir) / "initialize-close.db"
        store = MemoryStore.__new__(MemoryStore)
        store.db_path = db
        real_connect = MemoryStore._connect.__get__(store, MemoryStore)
        holder = {}

        class TrackingConnection:
            def __init__(self, inner):
                self.inner = inner
                self.closed = False

            def __enter__(self):
                self.inner.__enter__()
                return self

            def __exit__(self, exc_type, exc, tb):
                return self.inner.__exit__(exc_type, exc, tb)

            def __getattr__(self, name):
                return getattr(self.inner, name)

            def close(self):
                self.closed = True
                return self.inner.close()

        def tracked_connect():
            wrapped = TrackingConnection(real_connect())
            holder["conn"] = wrapped
            return wrapped

        store._connect = tracked_connect
        store._initialize()
        require(holder["conn"].closed, "PHASE3FINALA_INITIALIZE_CONNECTION_CLOSE_PASS")

def test_phase3finala_migration_closes_its_connection():
    from memory_store import MemoryStore
    with tempfile.TemporaryDirectory() as temp_dir:
        db = Path(temp_dir) / "migration-close.db"
        store = MemoryStore(str(db))
        real_connect = store._connect
        holder = {}

        class TrackingConnection:
            def __init__(self, inner):
                self.inner = inner
                self.closed = False
            def execute(self, *args, **kwargs):
                return self.inner.execute(*args, **kwargs)
            def commit(self):
                return self.inner.commit()
            def rollback(self):
                return self.inner.rollback()
            def close(self):
                self.closed = True
                return self.inner.close()
            def __enter__(self):
                self.inner.__enter__()
                return self
            def __exit__(self, exc_type, exc, tb):
                return self.inner.__exit__(exc_type, exc, tb)

        def tracked_connect():
            wrapped = TrackingConnection(real_connect())
            holder["conn"] = wrapped
            return wrapped

        store._connect = tracked_connect
        store._migrate_phase3finala_schema_if_needed()
        require(
            holder["conn"].closed,
            "PHASE3FINALA_MIGRATION_CONNECTION_CLOSE_PASS",
        )



def test_connect_context_manager_closes_connection():
    import sqlite3
    from memory_store import MemoryStore
    with tempfile.TemporaryDirectory() as temp_dir:
        store = MemoryStore(str(Path(temp_dir) / "context-close.db"))
        conn = None
        with store._connect() as managed:
            conn = managed
            managed.execute("SELECT 1").fetchone()
        closed = False
        try:
            conn.execute("SELECT 1")
        except sqlite3.ProgrammingError:
            closed = True
        require(closed, "PHASE3FINALA_CONNECT_CONTEXT_AUTO_CLOSE_PASS")

def _seed(store, suffix="LIVE", channel="WORDPRESS", max_attempts=2):
    from phase3l_test import create_channel_queue
    return create_channel_queue(store, channel=channel, suffix=suffix, max_attempts=max_attempts)


def _wp_metadata(expires="2099-01-01T00:00:00+00:00"):
    return {
        "channel": "WORDPRESS",
        "credential_type": "APP_PASSWORD_REF",
        "scopes": ["posts:write"],
        "expires_at": expires,
        "rotation_status": "ACTIVE",
        "label": "production-main",
    }


def test_confirm_safety_credentials_transport():
    from memory_store import MemoryStore
    from live_publish_confirm_service import LivePublishConfirmService
    from live_publishing_safety_service import LivePublishingSafetyService
    from credential_resolver import CredentialResolver
    from runtime_secret_provider import EnvSecretProvider
    from credential_health_service import CredentialHealthService
    from live_http_transport import LiveHttpTransport

    with tempfile.TemporaryDirectory() as temp_dir:
        store = MemoryStore(str(Path(temp_dir) / "live.db"))
        seeded = _seed(store, suffix="CONFIRM")
        queue_id = seeded["item"]["queue_id"]
        job = seeded["job"]
        confirms = LivePublishConfirmService(store, ttl_seconds=600)
        require(expect_error(lambda: confirms.create(queue_id=queue_id, approved_by="Agent 10", now="2026-08-16T00:00:00+00:00"), "LIVE_CONFIRM_CEO_REQUIRED"), "PHASE3FINALA_CONFIRM_CEO_ONLY_PASS")
        require(expect_error(lambda: confirms.create(queue_id=queue_id, approved_by="Publishing Operator", now="2026-08-16T00:00:00+00:00"), "LIVE_CONFIRM_CEO_REQUIRED"), "PHASE3FINALA_CONFIRM_OPERATOR_DENIED_PASS")
        confirm = confirms.create(queue_id=queue_id, approved_by="CEO", now="2026-08-16T00:00:00+00:00")
        require(confirm["status"] == "ACTIVE" and confirm["attempt_ordinal"] == 1, "PHASE3FINALA_CONFIRM_CREATED_PASS")
        require(expect_error(lambda: confirms.validate_for_claim(confirm["confirm_id"], queue_id=queue_id, attempt_ordinal=2, now="2026-08-16T00:01:00+00:00"), "LIVE_CONFIRM_ATTEMPT_MISMATCH"), "PHASE3FINALA_CONFIRM_ATTEMPT_BINDING_PASS")
        drift=dict(job); drift["target_ref"]="DRIFT-TARGET"
        require(expect_error(lambda: confirms.validate_for_claim(confirm["confirm_id"], queue_id=queue_id, attempt_ordinal=1, now="2026-08-16T00:01:00+00:00", job=drift), "LIVE_CONFIRM_TARGET_MISMATCH"), "PHASE3FINALA_CONFIRM_TARGET_DRIFT_PASS")
        drift=dict(job); drift["content_hash"]="0"*64
        require(expect_error(lambda: confirms.validate_for_claim(confirm["confirm_id"], queue_id=queue_id, attempt_ordinal=1, now="2026-08-16T00:01:00+00:00", job=drift), "LIVE_CONFIRM_CONTENT_MISMATCH"), "PHASE3FINALA_CONFIRM_CONTENT_DRIFT_PASS")
        drift=dict(job); drift["asset_snapshot"]=[{"asset_id":"DRIFT"}]
        require(expect_error(lambda: confirms.validate_for_claim(confirm["confirm_id"], queue_id=queue_id, attempt_ordinal=1, now="2026-08-16T00:01:00+00:00", job=drift), "LIVE_CONFIRM_ASSET_MISMATCH"), "PHASE3FINALA_CONFIRM_ASSET_DRIFT_PASS")
        expiring=confirms.create(queue_id=queue_id, approved_by="CEO", now="2026-08-16T00:00:00+00:00", ttl_seconds=1)
        require(expect_error(lambda: confirms.validate_for_claim(expiring["confirm_id"], queue_id=queue_id, attempt_ordinal=1, now="2026-08-16T00:00:02+00:00"), "LIVE_CONFIRM_EXPIRED"), "PHASE3FINALA_CONFIRM_EXPIRY_PASS")
        consumed = confirms.consume(confirm["confirm_id"], now="2026-08-16T00:01:00+00:00")
        require(consumed["status"] == "CONSUMED", "PHASE3FINALA_CONFIRM_CONSUME_PASS")
        require(expect_error(lambda: confirms.consume(confirm["confirm_id"], now="2026-08-16T00:01:01+00:00"), "LIVE_CONFIRM_NOT_ACTIVE"), "PHASE3FINALA_CONFIRM_SINGLE_USE_PASS")

        safety_off = LivePublishingSafetyService(store, environ={})
        require(expect_error(lambda: safety_off.check("WORDPRESS", job["target_ref"]), "LIVE_GLOBAL_DISABLED"), "PHASE3FINALA_GLOBAL_OFF_BLOCK_PASS")
        safety_provider_off = LivePublishingSafetyService(store, environ={"GLOBAL_LIVE_PUBLISHING_ENABLED":"true"})
        require(expect_error(lambda: safety_provider_off.check("WORDPRESS", job["target_ref"]), "LIVE_PROVIDER_DISABLED"), "PHASE3FINALA_PROVIDER_OFF_BLOCK_PASS")
        env = {
            "GLOBAL_LIVE_PUBLISHING_ENABLED": "true",
            "WORDPRESS_LIVE_ENABLED": "true",
            "WORDPRESS_CANARY_TARGETS": job["target_ref"],
        }
        safety = LivePublishingSafetyService(store, environ=env)
        require(expect_error(lambda: safety.check("WORDPRESS", job["target_ref"]), "LIVE_PROVIDER_NOT_ACTIVATED"), "PHASE3FINALA_DISABLED_BLOCK_PASS")
        require(expect_error(lambda: safety.set_activation("WORDPRESS", "PRODUCTION", promoted_by="CEO"), "LIVE_PROVIDER_CANARY_REQUIRED"), "PHASE3FINALA_CANARY_REQUIRED_PASS")
        require(expect_error(lambda: safety.set_activation("WORDPRESS", "CANARY", promoted_by="CEO", canary_targets=[]), "LIVE_CANARY_TARGET_REQUIRED"), "PHASE3FINALA_CANARY_TARGET_REQUIRED_PASS")
        safety.set_activation("WORDPRESS", "CANARY", promoted_by="CEO", canary_targets=[job["target_ref"]])
        require(safety.check("WORDPRESS", job["target_ref"])["allowed"], "PHASE3FINALA_CANARY_ALLOWED_PASS")
        require(expect_error(lambda: safety.check("WORDPRESS", "OTHER"), "LIVE_CANARY_TARGET_FORBIDDEN"), "PHASE3FINALA_CANARY_TARGET_BLOCK_PASS")
        promoted=safety.set_activation("WORDPRESS", "PRODUCTION", promoted_by="CEO", promotion_note="canary verified")
        require(promoted["activation_state"]=="PRODUCTION", "PHASE3FINALA_PRODUCTION_PROMOTION_PASS")
        conn = store._connect()
        try:
            events=[row[0] for row in conn.execute("SELECT event_type FROM marketing_workflow_audit_events WHERE entity_type='PUBLISH_PROVIDER' AND entity_id='WORDPRESS' ORDER BY rowid").fetchall()]
        finally:
            conn.close()
        require(events==["PROVIDER_CANARY_STARTED","PROVIDER_PRODUCTION_ACTIVATED"], "PHASE3FINALA_PROVIDER_PROMOTION_AUDIT_PASS")

        os.environ["MRHOMES_CRED_WORDPRESS_PRODUCTION_MAIN"] = "runtime-secret-value"
        resolver = CredentialResolver(secret_provider=EnvSecretProvider())
        resolved = resolver.resolve("WORDPRESS", "credential-ref://wordpress/production-main", _wp_metadata())
        require(resolved["secret"] == "runtime-secret-value" and "runtime-secret-value" not in repr(resolved["safe_context"]), "PHASE3FINALA_SECRET_RUNTIME_ONLY_PASS")

        health = CredentialHealthService(store, ttl_seconds=900)
        require(expect_error(lambda: health.record_health("credential-ref://wordpress/production-main", "WORDPRESS", "HEALTHY", checked_at="2026-08-16T00:00:00+00:00", safe_metadata={"access_token":"secret"}), "RAW_SECRET_FIELD_FORBIDDEN"), "PHASE3FINALA_HEALTH_SECRET_BLOCK_PASS")
        health.record_health("credential-ref://wordpress/production-main", "WORDPRESS", "HEALTHY", checked_at="2026-08-16T00:00:00+00:00")
        require(health.require_healthy("credential-ref://wordpress/production-main", now="2026-08-16T00:05:00+00:00")["status"] == "HEALTHY", "PHASE3FINALA_CREDENTIAL_HEALTH_PASS")
        require(expect_error(lambda: health.require_healthy("credential-ref://wordpress/production-main", now="2026-08-16T00:20:00+00:00"), "CREDENTIAL_HEALTH_STALE"), "PHASE3FINALA_CREDENTIAL_STALE_PASS")

        calls = []
        def fake_sender(**kwargs):
            calls.append(kwargs)
            return {"status_code": 200, "headers": {}, "body": b"{}"}
        require(expect_error(lambda: LiveHttpTransport().request("POST", "https://example.invalid/test"), "LIVE_TRANSPORT_SENDER_REQUIRED"), "PHASE3FINALA_TRANSPORT_NO_SENDER_FAIL_CLOSED_PASS")
        transport = LiveHttpTransport(sender=fake_sender, max_response_bytes=64)
        result = transport.request("POST", "https://example.invalid/test", headers={"X-Test":"1"}, body=b"{}")
        require(result["status_code"] == 200 and len(calls) == 1 and calls[0]["verify_tls"] is True and calls[0]["allow_redirects"] is False, "PHASE3FINALA_TRANSPORT_POLICY_PASS")
        require(expect_error(lambda: transport.request("GET", "http://example.invalid"), "LIVE_TRANSPORT_HTTPS_REQUIRED"), "PHASE3FINALA_TRANSPORT_HTTPS_PASS")


def test_live_preflight_and_engine():
    from memory_store import MemoryStore
    from publisher_adapter import PublisherAdapter
    from publisher_adapter_registry import PublisherAdapterRegistry
    from publishing_execution_service import PublishingExecutionService
    from publisher_execution_engine import PublisherExecutionEngine
    from live_publish_confirm_service import LivePublishConfirmService
    from live_publishing_safety_service import LivePublishingSafetyService
    from credential_health_service import CredentialHealthService
    from credential_resolver import CredentialResolver
    from runtime_secret_provider import EnvSecretProvider
    from live_preflight_service import LivePreflightService
    from publish_queue_service import PublishQueueService

    class FakeLive(PublisherAdapter):
        adapter_id="fake-live-wordpress"; channel="WORDPRESS"; execution_mode="LIVE"
        def __init__(self): self.calls=0
        def capabilities(self): return {"adapter_id":self.adapter_id,"channel":self.channel,"execution_mode":"LIVE","network_allowed":True}
        def execute(self, request):
            self.calls += 1
            return {"request_id":request["request_id"],"adapter_id":self.adapter_id,"channel":"WORDPRESS","status":"SUCCESS","execution_mode":"LIVE","idempotency_key":request["idempotency_key"],"provider_reference":"wp-live-123","message":"ok","error_code":"","retryable":False,"executed_at":"2026-08-16T00:02:00+00:00","network_used":True,"provider_request_id":"req-123","provider_http_status":201,"published_at":"2026-08-16T00:02:00+00:00","permalink":"https://example.invalid/p/123","failure_class":"","safe_error_code":"","safe_error_message":""}

    with tempfile.TemporaryDirectory() as temp_dir:
        store=MemoryStore(str(Path(temp_dir)/"engine.db"))
        seeded=_seed(store,suffix="ENGINE")
        job=seeded["job"]; queue=PublishQueueService(store)
        env={"GLOBAL_LIVE_PUBLISHING_ENABLED":"true","WORDPRESS_LIVE_ENABLED":"true","WORDPRESS_CANARY_TARGETS":job["target_ref"]}
        safety=LivePublishingSafetyService(store,environ=env); safety.set_activation("WORDPRESS","CANARY",promoted_by="CEO",canary_targets=[job["target_ref"]])
        os.environ["MRHOMES_CRED_WORDPRESS_PRODUCTION_MAIN"]="runtime-secret-value"
        health=CredentialHealthService(store,ttl_seconds=60)
        health.record_health("credential-ref://wordpress/production-main","WORDPRESS","HEALTHY",checked_at="2026-08-16T00:00:00+00:00")
        resolver=CredentialResolver(secret_provider=EnvSecretProvider())
        confirms=LivePublishConfirmService(store,ttl_seconds=600)
        confirm=confirms.create(queue_id=seeded["item"]["queue_id"],approved_by="CEO",now="2026-08-16T00:00:00+00:00")
        adapter=FakeLive(); registry=PublisherAdapterRegistry(); registry.register(adapter)
        execution=PublishingExecutionService(store,registry=registry)
        preflight=LivePreflightService(store,safety_service=safety,confirm_service=confirms,health_service=health,credential_resolver=resolver,execution_service=execution)
        # Failure before consume leaves confirm ACTIVE.
        require(expect_error(lambda: preflight.validate(queue_id=seeded["item"]["queue_id"],attempt_ordinal=1,confirm_id=confirm["confirm_id"],credential_ref="credential-ref://wordpress/production-main",credential_metadata=_wp_metadata(),now="2026-08-16T00:05:00+00:00"),"CREDENTIAL_HEALTH_STALE"),"PHASE3FINALA_PREFLIGHT_FAIL_PASS")
        require(confirms.get(confirm["confirm_id"])["status"]=="ACTIVE","PHASE3FINALA_PREFLIGHT_NO_CONSUME_PASS")
        health.record_health("credential-ref://wordpress/production-main","WORDPRESS","HEALTHY",checked_at="2026-08-16T00:01:00+00:00")
        claim=queue.claim_next(worker_id="10",now="2026-08-16T00:01:00+00:00")
        engine=PublisherExecutionEngine(store,execution_service=execution,live_preflight_service=preflight,live_confirm_service=confirms)
        result=engine.execute_claimed(claim["queue_id"],claim["claim_token"],credential_ref="credential-ref://wordpress/production-main",credential_metadata=_wp_metadata(),execution_mode="LIVE",live_confirm_id=confirm["confirm_id"],now="2026-08-16T00:01:30+00:00")
        require(result["ok"] is True and result["network_used"] is True and adapter.calls==1,"PHASE3FINALA_LIVE_ENGINE_CALL_PASS")
        require(confirms.get(confirm["confirm_id"])["status"]=="CONSUMED","PHASE3FINALA_LIVE_ENGINE_CONSUME_PASS")
        conn = store._connect()
        try:
            live_events=[row[0] for row in conn.execute("SELECT event_type FROM marketing_workflow_audit_events WHERE entity_type='PUBLISH_QUEUE' AND entity_id=? AND event_type LIKE 'LIVE_CALL_%' ORDER BY rowid",(claim["queue_id"],)).fetchall()]
        finally:
            conn.close()
        require(live_events==["LIVE_CALL_STARTED","LIVE_CALL_RESULT"],"PHASE3FINALA_LIVE_CALL_AUDIT_PASS")
        from delivery_receipt_service import DeliveryReceiptService
        from publish_state_service import PublishStateService
        receipt=DeliveryReceiptService(store).record_from_engine_result(result)
        state=PublishStateService(store).apply_receipt(receipt)
        require(receipt["execution_mode"]=="LIVE" and receipt["delivery_status"]=="LIVE_CONFIRMED" and receipt["network_used"] is True and state["current_state"]=="LIVE_CONFIRMED","PHASE3FINALA_LIVE_RECEIPT_STATE_PASS")
        missing_ref=dict(result); missing_ref["execution"]=dict(result["execution"]); missing_ref["execution"]["result"]=dict(result["execution"]["result"]); missing_ref["execution"]["result"]["provider_reference"]=""
        require(expect_error(lambda: DeliveryReceiptService(store).record_from_engine_result(missing_ref),"DELIVERY_RECEIPT_PROVIDER_REFERENCE_REQUIRED"),"PHASE3FINALA_LIVE_PROVIDER_REFERENCE_REQUIRED_PASS")
        bad=dict(result); bad["execution"]=dict(result["execution"]); bad["execution"]["result"]=dict(result["execution"]["result"]); bad["execution"]["result"]["raw_response"]={"token":"secret"}
        require(expect_error(lambda: DeliveryReceiptService(store).record_from_engine_result(bad),"DELIVERY_RECEIPT_RAW_EVIDENCE_FORBIDDEN"),"PHASE3FINALA_RAW_PROVIDER_EVIDENCE_BLOCK_PASS")


def test_unknown_delivery_reconciliation():
    from memory_store import MemoryStore
    from publisher_adapter import PublisherAdapter
    from publisher_adapter_registry import PublisherAdapterRegistry
    from publishing_execution_service import PublishingExecutionService
    from publisher_execution_engine import PublisherExecutionEngine
    from live_publish_confirm_service import LivePublishConfirmService
    from live_publishing_safety_service import LivePublishingSafetyService
    from credential_health_service import CredentialHealthService
    from credential_resolver import CredentialResolver
    from runtime_secret_provider import EnvSecretProvider
    from live_preflight_service import LivePreflightService
    from publish_queue_service import PublishQueueService
    from delivery_receipt_service import DeliveryReceiptService
    from publish_state_service import PublishStateService
    from publishing_recovery_coordinator import PublishingRecoveryCoordinator
    from publishing_reconciliation_service import PublishingReconciliationService

    class AmbiguousLive(PublisherAdapter):
        adapter_id="fake-live-ambiguous"; channel="WORDPRESS"; execution_mode="LIVE"
        def capabilities(self): return {"adapter_id":self.adapter_id,"channel":self.channel,"execution_mode":"LIVE","network_allowed":True}
        def execute(self, request):
            return {"request_id":request["request_id"],"adapter_id":self.adapter_id,"channel":"WORDPRESS","status":"FAILED","execution_mode":"LIVE","idempotency_key":request["idempotency_key"],"provider_reference":"ambiguous-attempt","message":"timeout","error_code":"TIMEOUT","retryable":False,"executed_at":"2026-08-16T00:02:00+00:00","network_used":True,"provider_request_id":"","provider_http_status":None,"published_at":"","permalink":"","failure_class":"AMBIGUOUS_NETWORK","safe_error_code":"TIMEOUT","safe_error_message":"provider outcome unknown"}

    with tempfile.TemporaryDirectory() as temp_dir:
        store=MemoryStore(str(Path(temp_dir)/"unknown.db"))
        seeded=_seed(store,suffix="UNKNOWN",max_attempts=1); job=seeded["job"]; queue=PublishQueueService(store)
        env={"GLOBAL_LIVE_PUBLISHING_ENABLED":"true","WORDPRESS_LIVE_ENABLED":"true","WORDPRESS_CANARY_TARGETS":job["target_ref"]}
        safety=LivePublishingSafetyService(store,environ=env); safety.set_activation("WORDPRESS","CANARY",promoted_by="CEO",canary_targets=[job["target_ref"]])
        os.environ["MRHOMES_CRED_WORDPRESS_PRODUCTION_MAIN"]="runtime-secret-value"
        health=CredentialHealthService(store,ttl_seconds=900); health.record_health("credential-ref://wordpress/production-main","WORDPRESS","HEALTHY",checked_at="2026-08-16T00:00:00+00:00")
        resolver=CredentialResolver(secret_provider=EnvSecretProvider()); confirms=LivePublishConfirmService(store,ttl_seconds=600)
        confirm=confirms.create(queue_id=seeded["item"]["queue_id"],approved_by="CEO",now="2026-08-16T00:00:00+00:00")
        adapter=AmbiguousLive(); registry=PublisherAdapterRegistry(); registry.register(adapter); execution=PublishingExecutionService(store,registry=registry)
        preflight=LivePreflightService(store,safety_service=safety,confirm_service=confirms,health_service=health,credential_resolver=resolver,execution_service=execution)
        claim=queue.claim_next(worker_id="10",now="2026-08-16T00:01:00+00:00")
        engine=PublisherExecutionEngine(store,execution_service=execution,live_preflight_service=preflight,live_confirm_service=confirms)
        result=engine.execute_claimed(claim["queue_id"],claim["claim_token"],credential_ref="credential-ref://wordpress/production-main",credential_metadata=_wp_metadata(),execution_mode="LIVE",live_confirm_id=confirm["confirm_id"],now="2026-08-16T00:01:30+00:00")
        receipt=DeliveryReceiptService(store).record_from_engine_result(result); state=PublishStateService(store).apply_receipt(receipt)
        require(receipt["delivery_status"]=="UNKNOWN_DELIVERY" and state["current_state"]=="UNKNOWN_DELIVERY","PHASE3FINALA_UNKNOWN_DELIVERY_PASS")
        require(expect_error(lambda: confirms.create(queue_id=claim["queue_id"],approved_by="CEO",now="2026-08-16T00:03:00+00:00"),"LIVE_CONFIRM_UNKNOWN_DELIVERY_BLOCKED"),"PHASE3FINALA_UNKNOWN_NEW_CONFIRM_BLOCK_PASS")
        recovery=PublishingRecoveryCoordinator(store)
        require(expect_error(lambda: recovery.recover_failed(claim["queue_id"],approved_by="CEO",approval_note="retry",now="2026-08-16T00:03:00+00:00"),"PUBLISH_RECOVERY_UNKNOWN_DELIVERY_BLOCKED"),"PHASE3FINALA_UNKNOWN_RECOVERY_BLOCK_PASS")
        reconcile=PublishingReconciliationService(store)
        require(expect_error(lambda: reconcile.resolve_not_delivered(claim["queue_id"],resolved_by="Agent 10",resolution_note="checked"),"PUBLISH_RECONCILIATION_AUTHORITY_REQUIRED"),"PHASE3FINALA_RECONCILIATION_AUTHORITY_PASS")
        resolved=reconcile.resolve_not_delivered(claim["queue_id"],resolved_by="Publishing Operator",resolution_note="provider checked: not delivered")
        require(resolved["publish_state"]["current_state"]=="LIVE_FAILED","PHASE3FINALA_RECONCILIATION_NOT_DELIVERED_PASS")
        recovered=recovery.recover_failed(claim["queue_id"],approved_by="CEO",approval_note="reconciled not delivered; eligible for a future CEO-confirmed LIVE attempt",now="2026-08-16T00:03:00+00:00",retry_delay_seconds=1)
        before_attempts=recovered["queue"]["attempt_count"]
        from publishing_retry_coordinator import PublishingRetryCoordinator
        auto=PublishingRetryCoordinator(store).run_next_due(worker_id="10",now="2026-08-16T00:03:02+00:00")
        after=queue.get(claim["queue_id"])
        require(auto is None and after["status"]=="RETRY_WAIT" and after["attempt_count"]==before_attempts,"PHASE3FINALA_LIVE_FAILED_AUTO_RETRY_BLOCK_PASS")


def test_dashboard_api_ui_contracts():
    from memory_store import MemoryStore
    from publishing_dashboard_service import PublishingDashboardService
    from live_publishing_safety_service import LivePublishingSafetyService
    from live_publish_confirm_service import LivePublishConfirmService
    from credential_health_service import CredentialHealthService

    with tempfile.TemporaryDirectory() as temp_dir:
        store=MemoryStore(str(Path(temp_dir)/"dashboard.db"))
        seeded=_seed(store,suffix="DASH")
        job=seeded["job"]
        safety=LivePublishingSafetyService(store,environ={"GLOBAL_LIVE_PUBLISHING_ENABLED":"false"})
        safety.set_activation("WORDPRESS","CANARY",promoted_by="CEO",canary_targets=[job["target_ref"]])
        health=CredentialHealthService(store,ttl_seconds=900)
        health.record_health("credential-ref://wordpress/production-main","WORDPRESS","HEALTHY",checked_at="2026-08-16T00:00:00+00:00")
        LivePublishConfirmService(store,ttl_seconds=600).create(queue_id=seeded["item"]["queue_id"],approved_by="CEO",now="2026-08-16T00:00:00+00:00")
        dash=PublishingDashboardService(store).build_dashboard()
        require(all(k in dash for k in ("providers","credential_health","live_confirms","reconciliations")),"PHASE3FINALA_DASHBOARD_LIVE_SECTIONS_PASS")
        require(dash["providers"][0]["activation_state"]=="CANARY" and dash["credential_health"][0]["status"]=="HEALTHY","PHASE3FINALA_DASHBOARD_LIVE_PROJECTION_PASS")
        serialized=repr(dash).lower()
        require("runtime-secret-value" not in serialized and "access_token" not in serialized,"PHASE3FINALA_DASHBOARD_SECRET_SAFE_PASS")

    api_source=Path("api.py").read_text(encoding="utf-8")
    for route in (
        "/api/publishing/live-confirms",
        "/api/publishing/providers/<channel>/promotion",
        "/api/publishing/queue/<queue_id>/reconcile-delivered",
        "/api/publishing/queue/<queue_id>/reconcile-not-delivered",
    ):
        require(route in api_source,"PHASE3FINALA_API_ROUTE_"+route.upper().replace("/","_").replace("<","").replace(">","").replace("-","_")+"_PASS")
    combined=(Path("workspace.html").read_text(encoding="utf-8")+Path("workspace.js").read_text(encoding="utf-8")).lower()
    require("live publishing safety" in combined and "reconcile" in combined,"PHASE3FINALA_UI_LIVE_SAFETY_PASS")
    for forbidden in ("force publish","publish now","retry now"):
        require(forbidden not in combined,"PHASE3FINALA_UI_FORBIDDEN_"+forbidden.upper().replace(" ","_")+"_PASS")


def test_source_safety():
    files = [
        "src/foundations/live_publishing_contracts.py",
        "live_publish_confirm_service.py",
        "live_publishing_safety_service.py",
        "runtime_secret_provider.py",
        "credential_resolver.py",
        "credential_health_service.py",
        "live_http_transport.py",
        "live_preflight_service.py",
        "publishing_reconciliation_service.py",
        "publisher_execution_engine.py",
        "publishing_execution_service.py",
        "publisher_adapter_registry.py",
    ]
    text = "\n".join(Path(name).read_text(encoding="utf-8") for name in files).lower()
    for token, marker in (
        ("graph.facebook.com", "GRAPH_FACEBOOK_COM"),
        ("api.telegram.org", "API_TELEGRAM_ORG"),
        ("instagram.com/", "INSTAGRAM_COM"),
        ("wordpress.com/wp-json", "WORDPRESS_COM_WP_JSON"),
        ("import requests", "IMPORT_REQUESTS"),
        ("import httpx", "IMPORT_HTTPX"),
        ("from requests", "FROM_REQUESTS"),
        ("from httpx", "FROM_HTTPX"),
    ):
        require(token not in text, "PHASE3FINALA_SOURCE_SAFETY_" + marker + "_PASS")

if __name__ == "__main__":
    test_registry_contracts()
    test_live_schema()
    test_initialize_closes_its_connection()
    test_phase3finala_migration_closes_its_connection()
    test_connect_context_manager_closes_connection()
    test_confirm_safety_credentials_transport()
    test_live_preflight_and_engine()
    test_unknown_delivery_reconciliation()
    test_dashboard_api_ui_contracts()
    test_source_safety()
    print("PHASE3FINAL_A_LIVE_PUBLISHING_SAFETY_PASS = True")
