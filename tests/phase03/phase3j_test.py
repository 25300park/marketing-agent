# -*- coding: utf-8 -*-
import subprocess
import sys
import tempfile
from pathlib import Path


BASE_NOW = "2026-08-15T01:00:00+00:00"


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


def seed_queue(
    store,
    *,
    queue_id,
    scheduled_for=BASE_NOW,
    max_attempts=3,
):
    from phase2j_test import prepare_preview_job
    from publish_queue_service import PublishQueueService

    (
        content_id,
        approval,
        ceo,
        publisher,
        job,
    ) = prepare_preview_job(store)

    queue = PublishQueueService(store)
    item = queue.enqueue(
        job["job_id"],
        {
            "queue_id": queue_id,
            "scheduled_for": scheduled_for,
            "priority": 50,
            "max_attempts": max_attempts,
        },
    )
    return {
        "content_id": content_id,
        "approval": approval,
        "ceo": ceo,
        "publisher": publisher,
        "job": job,
        "queue": queue,
        "item": item,
    }


def result_adapter(
    *,
    status,
    retryable,
    error_code,
    counter=None,
):
    from publisher_adapter import PublisherAdapter
    from src.foundations.publishing_contracts import (
        EXECUTION_MODE_NO_NETWORK,
        utc_now,
    )

    class Adapter(PublisherAdapter):
        adapter_id = "PHASE3J_RESULT_ADAPTER"
        channel = "INSTAGRAM"
        execution_mode = EXECUTION_MODE_NO_NETWORK

        def capabilities(self):
            return {
                "adapter_id": self.adapter_id,
                "channel": self.channel,
                "execution_mode": self.execution_mode,
                "mock_only": True,
                "network_allowed": False,
            }

        def execute(self, request):
            if counter is not None:
                counter["count"] += 1
            return {
                "request_id": request["request_id"],
                "adapter_id": self.adapter_id,
                "channel": request["channel"],
                "status": status,
                "execution_mode": EXECUTION_MODE_NO_NETWORK,
                "idempotency_key": request["idempotency_key"],
                "provider_reference": (
                    "mock-phase3j://"
                    + request["idempotency_key"]
                ),
                "message": "PHASE3J_TEST_RESULT",
                "error_code": error_code,
                "retryable": retryable,
                "executed_at": utc_now(),
                "network_used": False,
            }

    return Adapter()


def make_execution_service(store, adapter):
    from publisher_adapter_registry import PublisherAdapterRegistry
    from publishing_execution_service import PublishingExecutionService

    registry = PublisherAdapterRegistry()
    registry.register(adapter)
    return PublishingExecutionService(
        store,
        registry=registry,
    )


class FailingReceiptService:
    def __init__(self):
        self.calls = 0

    def record_from_engine_result(self, engine_result):
        self.calls += 1
        raise ValueError(
            "DELIVERY_RECEIPT_IDEMPOTENCY_CONFLICT"
        )


def run_worker(db_path):
    from memory_store import MemoryStore
    from publishing_retry_coordinator import (
        PublishingRetryCoordinator,
    )
    from publishing_recovery_coordinator import (
        PublishingRecoveryCoordinator,
    )
    from publisher_execution_engine import (
        PublisherExecutionEngine,
    )
    from delivery_receipt_service import (
        DeliveryReceiptService,
    )
    from publish_state_service import (
        PublishStateService,
    )

    # 1) Due SCHEDULED -> DISPATCHED + MOCK_CONFIRMED.
    store = MemoryStore(db_path)
    s = seed_queue(
        store,
        queue_id="QUEUE_PHASE3J_SUCCESS",
    )
    retry = PublishingRetryCoordinator(store)
    success = retry.run_next_due(
        worker_id="10",
        now=BASE_NOW,
    )
    require(
        success["ok"] is True
        and success["queue"]["status"] == "DISPATCHED"
        and success["publish_state"]["current_state"]
            == "MOCK_CONFIRMED"
        and success["receipt"]["delivery_status"]
            == "MOCK_CONFIRMED",
        "PHASE3J_SCHEDULED_SUCCESS_PASS",
    )

    # DISPATCHED not retried.
    require(
        retry.run_next_due(
            worker_id="10",
            now=BASE_NOW,
        ) is None,
        "PHASE3J_DISPATCHED_NOT_RETRIED_PASS",
    )

    # 2) Retryable failure -> RETRY_WAIT + MOCK_FAILED.
    db2 = str(Path(db_path).with_name("phase3j_retryable.db"))
    store2 = MemoryStore(db2)
    s2 = seed_queue(
        store2,
        queue_id="QUEUE_PHASE3J_RETRYABLE",
        max_attempts=3,
    )
    exec2 = make_execution_service(
        store2,
        result_adapter(
            status="FAILED",
            retryable=True,
            error_code="TIMEOUT",
        ),
    )
    engine2 = PublisherExecutionEngine(
        store2,
        execution_service=exec2,
    )
    retry2 = PublishingRetryCoordinator(
        store2,
        execution_engine=engine2,
    )
    failed = retry2.run_next_due(
        worker_id="10",
        now=BASE_NOW,
        retry_delay_seconds=60,
    )
    require(
        failed["ok"] is False
        and failed["queue"]["status"] == "RETRY_WAIT"
        and failed["publish_state"]["current_state"]
            == "MOCK_FAILED"
        and failed["receipt"]["retryable"] is True
        and failed["queue"]["attempt_count"] == 1,
        "PHASE3J_RETRYABLE_FAILURE_PASS",
    )

    # Not due yet -> no retry.
    require(
        retry2.run_next_due(
            worker_id="10",
            now="2026-08-15T01:00:30+00:00",
        ) is None,
        "PHASE3J_NOT_DUE_NOT_EXECUTED_PASS",
    )

    # 3) Existing RETRY_WAIT becomes claimable when due.
    # To avoid conflicting Phase 3-I evidence for the same idempotency key,
    # use a queue item placed in RETRY_WAIT before any Phase 3 execution.
    db3 = str(Path(db_path).with_name("phase3j_retrywait.db"))
    store3 = MemoryStore(db3)
    s3 = seed_queue(
        store3,
        queue_id="QUEUE_PHASE3J_RETRYWAIT",
        max_attempts=3,
    )
    with store3._connect() as conn:
        conn.execute(
            """
            UPDATE marketing_publish_queue
            SET status = 'RETRY_WAIT',
                next_attempt_at = ?,
                last_error = 'PRE_EXECUTION_WAIT'
            WHERE queue_id = ?
            """,
            (
                BASE_NOW,
                s3["item"]["queue_id"],
            ),
        )
        conn.commit()
    retry3 = PublishingRetryCoordinator(store3)
    retried = retry3.run_next_due(
        worker_id="Agent 10",
        now=BASE_NOW,
    )
    require(
        retried["ok"] is True
        and retried["queue"]["status"] == "DISPATCHED"
        and retried["queue"]["attempt_count"] == 1
        and retried["publish_state"]["current_state"]
            == "MOCK_CONFIRMED",
        "PHASE3J_RETRY_WAIT_EXECUTION_PASS",
    )

    # 4) Exhausted failure -> FAILED + MOCK_FAILED.
    db4 = str(Path(db_path).with_name("phase3j_terminal.db"))
    store4 = MemoryStore(db4)
    s4 = seed_queue(
        store4,
        queue_id="QUEUE_PHASE3J_TERMINAL",
        max_attempts=1,
    )
    exec4 = make_execution_service(
        store4,
        result_adapter(
            status="FAILED",
            retryable=False,
            error_code="PROVIDER_ERROR",
        ),
    )
    engine4 = PublisherExecutionEngine(
        store4,
        execution_service=exec4,
    )
    retry4 = PublishingRetryCoordinator(
        store4,
        execution_engine=engine4,
    )
    terminal = retry4.run_next_due(
        worker_id="10",
        now=BASE_NOW,
    )
    require(
        terminal["ok"] is False
        and terminal["queue"]["status"] == "FAILED"
        and terminal["publish_state"]["current_state"]
            == "MOCK_FAILED",
        "PHASE3J_TERMINAL_FAILURE_PASS",
    )

    # FAILED never automatically retried.
    require(
        retry4.run_next_due(
            worker_id="10",
            now="2026-08-15T02:00:00+00:00",
        ) is None,
        "PHASE3J_FAILED_NOT_AUTO_RETRIED_PASS",
    )

    # 5) Manual recovery gate requirements.
    recovery4 = PublishingRecoveryCoordinator(store4)
    require(
        expect_error(
            lambda: recovery4.recover_failed(
                s4["item"]["queue_id"],
                approved_by="",
                approval_note="approved",
                now=BASE_NOW,
            ),
            "PUBLISH_RECOVERY_APPROVED_BY_REQUIRED",
        ),
        "PHASE3J_RECOVERY_APPROVER_REQUIRED_PASS",
    )
    require(
        expect_error(
            lambda: recovery4.recover_failed(
                s4["item"]["queue_id"],
                approved_by="CEO",
                approval_note="",
                now=BASE_NOW,
            ),
            "PUBLISH_RECOVERY_APPROVAL_NOTE_REQUIRED",
        ),
        "PHASE3J_RECOVERY_NOTE_REQUIRED_PASS",
    )

    # 6) FAILED with remaining budget can be manually recovered,
    # preserving attempts and receipts, and writes safe audit evidence.
    db5 = str(Path(db_path).with_name("phase3j_manual_recovery.db"))
    store5 = MemoryStore(db5)
    s5 = seed_queue(
        store5,
        queue_id="QUEUE_PHASE3J_MANUAL_RECOVERY",
        max_attempts=3,
    )
    # Create one canonical failure receipt first.
    exec5 = make_execution_service(
        store5,
        result_adapter(
            status="FAILED",
            retryable=False,
            error_code="PROVIDER_ERROR",
        ),
    )
    engine5 = PublisherExecutionEngine(
        store5,
        execution_service=exec5,
    )
    retry5 = PublishingRetryCoordinator(
        store5,
        execution_engine=engine5,
    )
    first_fail = retry5.run_next_due(
        worker_id="10",
        now=BASE_NOW,
    )
    require(
        first_fail["queue"]["status"] == "RETRY_WAIT",
        "PHASE3J_PRE_RECOVERY_FAILURE_PASS",
    )
    # Simulate an operator-classified terminal state while preserving
    # attempt history and existing receipt evidence.
    with store5._connect() as conn:
        conn.execute(
            """
            UPDATE marketing_publish_queue
            SET status = 'FAILED',
                last_error = 'MANUAL_TERMINAL_CLASSIFICATION'
            WHERE queue_id = ?
            """,
            (s5["item"]["queue_id"],),
        )
        conn.commit()

    receipts_before = DeliveryReceiptService(store5).list_receipts(
        queue_id=s5["item"]["queue_id"]
    )
    queue_before = s5["queue"].get(
        s5["item"]["queue_id"]
    )
    recovery5 = PublishingRecoveryCoordinator(store5)
    recovered = recovery5.recover_failed(
        s5["item"]["queue_id"],
        approved_by="CEO",
        approval_note="Manual retry approved after review.",
        now=BASE_NOW,
        retry_delay_seconds=1,
    )
    receipts_after = DeliveryReceiptService(store5).list_receipts(
        queue_id=s5["item"]["queue_id"]
    )
    require(
        recovered["recovered"] is True
        and recovered["queue"]["status"] == "RETRY_WAIT"
        and recovered["queue"]["attempt_count"]
            == queue_before["attempt_count"]
        and recovered["queue"]["max_attempts"]
            == queue_before["max_attempts"] + 1
        and len(receipts_after) == len(receipts_before)
        and recovered["audit"]["event_type"]
            == "PUBLISH_RECOVERY_APPROVED",
        "PHASE3J_MANUAL_RECOVERY_PASS",
    )

    # 7) MOCK_CONFIRMED blocks recovery.
    db6 = str(Path(db_path).with_name("phase3j_mock_confirmed.db"))
    store6 = MemoryStore(db6)
    s6 = seed_queue(
        store6,
        queue_id="QUEUE_PHASE3J_CONFIRMED",
    )
    success6 = PublishingRetryCoordinator(store6).run_next_due(
        worker_id="10",
        now=BASE_NOW,
    )
    with store6._connect() as conn:
        conn.execute(
            """
            UPDATE marketing_publish_queue
            SET status = 'FAILED',
                last_error = 'SIMULATED_OPERATOR_ERROR'
            WHERE queue_id = ?
            """,
            (s6["item"]["queue_id"],),
        )
        conn.commit()
    recovery6 = PublishingRecoveryCoordinator(store6)
    require(
        expect_error(
            lambda: recovery6.recover_failed(
                s6["item"]["queue_id"],
                approved_by="CEO",
                approval_note="Should be blocked.",
                now=BASE_NOW,
            ),
            "PUBLISH_RECOVERY_MOCK_CONFIRMED_BLOCKED",
        ),
        "PHASE3J_MOCK_CONFIRMED_RECOVERY_BLOCK_PASS",
    )

    # 8) Revoked CEO approval blocks recovery with no mutation.
    db7 = str(Path(db_path).with_name("phase3j_revoke.db"))
    store7 = MemoryStore(db7)
    s7 = seed_queue(
        store7,
        queue_id="QUEUE_PHASE3J_REVOKE",
    )
    with store7._connect() as conn:
        conn.execute(
            """
            UPDATE marketing_publish_queue
            SET status = 'FAILED',
                last_error = 'FAILED_BEFORE_RECOVERY'
            WHERE queue_id = ?
            """,
            (s7["item"]["queue_id"],),
        )
        conn.commit()
    s7["ceo"].revoke(
        s7["approval"]["approval_id"],
        note="Revoked before recovery.",
        actor="CEO",
    )
    before7 = s7["queue"].get(s7["item"]["queue_id"])
    recovery7 = PublishingRecoveryCoordinator(store7)
    require(
        expect_error(
            lambda: recovery7.recover_failed(
                s7["item"]["queue_id"],
                approved_by="CEO",
                approval_note="Retry request.",
                now=BASE_NOW,
            ),
            "PUBLISHER_JOB_REQUIRES_APPROVED_CEO",
        )
        and s7["queue"].get(s7["item"]["queue_id"]) == before7,
        "PHASE3J_REVOKED_APPROVAL_BLOCK_PASS",
    )

    # 9) Content drift blocks manual recovery without mutation.
    db_content = str(Path(db_path).with_name("phase3j_content_drift.db"))
    store_content = MemoryStore(db_content)
    s_content = seed_queue(
        store_content,
        queue_id="QUEUE_PHASE3J_CONTENT_DRIFT",
    )
    with store_content._connect() as conn:
        conn.execute(
            """
            UPDATE marketing_publish_queue
            SET status = 'FAILED',
                last_error = 'FAILED_BEFORE_RECOVERY'
            WHERE queue_id = ?
            """,
            (s_content["item"]["queue_id"],),
        )
        conn.execute(
            """
            UPDATE content_objects
            SET content_hash = 'phase3j-drifted-content-hash'
            WHERE content_id = ?
              AND content_version = ?
            """,
            (
                s_content["job"]["content_id"],
                s_content["job"]["content_version"],
            ),
        )
        conn.commit()
    before_content = s_content["queue"].get(
        s_content["item"]["queue_id"]
    )
    recovery_content = PublishingRecoveryCoordinator(
        store_content
    )
    require(
        expect_error(
            lambda: recovery_content.recover_failed(
                s_content["item"]["queue_id"],
                approved_by="CEO",
                approval_note="Retry request.",
                now=BASE_NOW,
            ),
            "PUBLISHER_JOB_AUTHORIZATION_INVALID",
        )
        and s_content["queue"].get(
            s_content["item"]["queue_id"]
        ) == before_content,
        "PHASE3J_CONTENT_DRIFT_BLOCK_PASS",
    )

    # 10) Asset not-ready blocks manual recovery without mutation.
    db_asset = str(Path(db_path).with_name("phase3j_asset_drift.db"))
    store_asset = MemoryStore(db_asset)
    s_asset = seed_queue(
        store_asset,
        queue_id="QUEUE_PHASE3J_ASSET_DRIFT",
    )
    asset_id = s_asset["job"]["asset_snapshot"][0]["asset_id"]
    with store_asset._connect() as conn:
        conn.execute(
            """
            UPDATE marketing_publish_queue
            SET status = 'FAILED',
                last_error = 'FAILED_BEFORE_RECOVERY'
            WHERE queue_id = ?
            """,
            (s_asset["item"]["queue_id"],),
        )
        conn.execute(
            """
            UPDATE marketing_assets
            SET status = 'GENERATED'
            WHERE asset_id = ?
            """,
            (asset_id,),
        )
        conn.commit()
    before_asset = s_asset["queue"].get(
        s_asset["item"]["queue_id"]
    )
    recovery_asset = PublishingRecoveryCoordinator(
        store_asset
    )
    require(
        expect_error(
            lambda: recovery_asset.recover_failed(
                s_asset["item"]["queue_id"],
                approved_by="CEO",
                approval_note="Retry request.",
                now=BASE_NOW,
            ),
            "PUBLISHER_ASSET_NOT_READY",
        )
        and s_asset["queue"].get(
            s_asset["item"]["queue_id"]
        ) == before_asset,
        "PHASE3J_ASSET_DRIFT_BLOCK_PASS",
    )

    # 11) Exhausted automatic retry budget is exactly the terminal FAILED
    # condition Manual Recovery may override by one explicit human-approved
    # attempt while preserving attempt_count.
    exhausted_before = recovery4.queue.get(
        s4["item"]["queue_id"]
    )
    exhausted_recovered = recovery4.recover_failed(
        s4["item"]["queue_id"],
        approved_by="CEO",
        approval_note="One additional attempt approved after exhausted budget.",
        now=BASE_NOW,
        retry_delay_seconds=1,
    )
    require(
        exhausted_recovered["queue"]["status"] == "RETRY_WAIT"
        and exhausted_recovered["queue"]["attempt_count"]
            == exhausted_before["attempt_count"]
        and exhausted_recovered["queue"]["max_attempts"]
            == exhausted_before["max_attempts"] + 1,
        "PHASE3J_EXHAUSTED_BUDGET_MANUAL_EXTENSION_PASS",
    )

    # 12) Evidence-layer failure must not re-execute adapter.
    db8 = str(Path(db_path).with_name("phase3j_evidence_fail.db"))
    store8 = MemoryStore(db8)
    s8 = seed_queue(
        store8,
        queue_id="QUEUE_PHASE3J_EVIDENCE_FAIL",
    )
    counter = {"count": 0}
    exec8 = make_execution_service(
        store8,
        result_adapter(
            status="SUCCESS",
            retryable=False,
            error_code="",
            counter=counter,
        ),
    )
    engine8 = PublisherExecutionEngine(
        store8,
        execution_service=exec8,
    )
    failing_receipts = FailingReceiptService()
    retry8 = PublishingRetryCoordinator(
        store8,
        execution_engine=engine8,
        receipt_service=failing_receipts,
    )
    evidence_failure = retry8.run_next_due(
        worker_id="10",
        now=BASE_NOW,
    )
    require(
        evidence_failure["ok"] is False
        and evidence_failure["evidence_error"]
            == "DELIVERY_RECEIPT_IDEMPOTENCY_CONFLICT"
        and counter["count"] == 1
        and failing_receipts.calls == 1
        and s8["queue"].get(
            s8["item"]["queue_id"]
        )["status"] == "DISPATCHED",
        "PHASE3J_EVIDENCE_FAILURE_NO_REEXECUTION_PASS",
    )

    # 13) Agent 10 authority remains enforced.
    db9 = str(Path(db_path).with_name("phase3j_authority.db"))
    store9 = MemoryStore(db9)
    seed_queue(
        store9,
        queue_id="QUEUE_PHASE3J_AUTHORITY",
    )
    retry9 = PublishingRetryCoordinator(store9)
    require(
        expect_error(
            lambda: retry9.run_next_due(
                worker_id="09",
                now=BASE_NOW,
            ),
            "PUBLISH_QUEUE_AGENT10_REQUIRED",
        ),
        "PHASE3J_AGENT10_AUTHORITY_PASS",
    )

    # 14) Safe audit: no secret-bearing values.
    audits = recovered["audit"]
    require(
        "credential" not in str(audits).lower()
        and "token" not in str(audits).lower()
        and "private_key" not in str(audits).lower(),
        "PHASE3J_SAFE_RECOVERY_AUDIT_PASS",
    )

    print("PHASE3J_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase3j_test.db"
        result = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--worker",
                str(db_path),
            ],
            text=True,
            capture_output=True,
        )
        if result.stdout:
            print(result.stdout, end="")
        if result.stderr:
            print(
                result.stderr,
                end="",
                file=sys.stderr,
            )
        require(
            result.returncode == 0,
            "PHASE3J_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE3J_RETRY_IDEMPOTENCY_RECOVERY_PASS = True"
    )


if __name__ == "__main__":
    if (
        len(sys.argv) >= 3
        and sys.argv[1] == "--worker"
    ):
        run_worker(sys.argv[2])
    else:
        run_parent()
