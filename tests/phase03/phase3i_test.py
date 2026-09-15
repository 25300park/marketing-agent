# -*- coding: utf-8 -*-
import copy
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


def make_claimed_queue(
    store,
    *,
    queue_id,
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
    queue.enqueue(
        job["job_id"],
        {
            "queue_id": queue_id,
            "scheduled_for": BASE_NOW,
            "priority": 50,
            "max_attempts": max_attempts,
        },
    )
    claimed = queue.claim_next(
        worker_id="10",
        now=BASE_NOW,
        lease_seconds=300,
    )
    return {
        "content_id": content_id,
        "approval": approval,
        "ceo": ceo,
        "publisher": publisher,
        "job": job,
        "queue": queue,
        "claimed": claimed,
    }


def result_adapter(
    *,
    status,
    retryable,
    error_code,
):
    from publisher_adapter import PublisherAdapter
    from src.foundations.publishing_contracts import (
        EXECUTION_MODE_NO_NETWORK,
        utc_now,
    )

    class Adapter(PublisherAdapter):
        adapter_id = "PHASE3I_RESULT_ADAPTER"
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
            return {
                "request_id": request["request_id"],
                "adapter_id": self.adapter_id,
                "channel": request["channel"],
                "status": status,
                "execution_mode": EXECUTION_MODE_NO_NETWORK,
                "idempotency_key": request["idempotency_key"],
                "provider_reference": (
                    "mock-phase3i://"
                    + request["idempotency_key"]
                ),
                "message": "PHASE3I_TEST_RESULT",
                "error_code": error_code,
                "retryable": retryable,
                "executed_at": utc_now(),
                "network_used": False,
            }

    return Adapter()


def engine_result(
    store,
    *,
    queue_id,
    status="SUCCESS",
    retryable=False,
    error_code="",
    max_attempts=3,
):
    from publisher_execution_engine import PublisherExecutionEngine
    from publishing_execution_service import PublishingExecutionService
    from publisher_adapter_registry import PublisherAdapterRegistry

    seeded = make_claimed_queue(
        store,
        queue_id=queue_id,
        max_attempts=max_attempts,
    )

    if status == "SUCCESS":
        engine = PublisherExecutionEngine(store)
    else:
        registry = PublisherAdapterRegistry()
        registry.register(
            result_adapter(
                status=status,
                retryable=retryable,
                error_code=error_code,
            )
        )
        execution = PublishingExecutionService(
            store,
            registry=registry,
        )
        engine = PublisherExecutionEngine(
            store,
            execution_service=execution,
        )

    result = engine.execute_claimed(
        seeded["claimed"]["queue_id"],
        seeded["claimed"]["claim_token"],
        retry_delay_seconds=60,
        now=BASE_NOW,
    )
    return seeded, result


def run_worker(db_path):
    from memory_store import MemoryStore
    from delivery_receipt_service import DeliveryReceiptService
    from publish_state_service import PublishStateService

    store = MemoryStore(db_path)
    receipt_service = DeliveryReceiptService(store)
    state_service = PublishStateService(store)

    # Phase 3-H must not auto-create a receipt.
    seeded, success_engine = engine_result(
        store,
        queue_id="QUEUE_PHASE3I_SUCCESS",
    )
    require(
        receipt_service.list_receipts() == [],
        "PHASE3I_EXPLICIT_RECORDING_ONLY_PASS",
    )

    before_queue = seeded["queue"].get(
        seeded["claimed"]["queue_id"]
    )
    receipt = receipt_service.record_from_engine_result(
        success_engine
    )
    after_queue = seeded["queue"].get(
        seeded["claimed"]["queue_id"]
    )

    require(
        receipt["delivery_status"] == "MOCK_CONFIRMED"
        and receipt["execution_status"] == "SUCCESS"
        and receipt["network_used"] is False
        and receipt["queue_id"] == before_queue["queue_id"]
        and receipt["job_id"] == seeded["job"]["job_id"]
        and bool(receipt["receipt_hash"])
        and len(receipt["execution_attempt_key"]) == 64
        and receipt["execution_attempt_key"]
            == success_engine["execution_attempt_key"],
        "PHASE3I_SUCCESS_RECEIPT_PASS",
    )
    require(
        before_queue == after_queue,
        "PHASE3I_NO_QUEUE_MUTATION_PASS",
    )

    state = state_service.apply_receipt(receipt)
    require(
        state["current_state"] == "MOCK_CONFIRMED"
        and state["last_receipt_id"] == receipt["receipt_id"]
        and state["queue_id"] == receipt["queue_id"]
        and state["job_id"] == receipt["job_id"],
        "PHASE3I_MOCK_CONFIRMED_STATE_PASS",
    )

    # Identical canonical evidence must be idempotent.
    repeated = receipt_service.record_from_engine_result(
        success_engine
    )
    require(
        repeated["receipt_id"] == receipt["receipt_id"]
        and repeated["receipt_hash"] == receipt["receipt_hash"],
        "PHASE3I_RECEIPT_IDEMPOTENCY_PASS",
    )

    # Retryable failure becomes MOCK_FAILED without changing Queue.
    db2 = str(Path(db_path).with_name("phase3i_failure.db"))
    store2 = MemoryStore(db2)
    receipts2 = DeliveryReceiptService(store2)
    states2 = PublishStateService(store2)
    seeded2, failed_engine = engine_result(
        store2,
        queue_id="QUEUE_PHASE3I_FAILURE",
        status="FAILED",
        retryable=True,
        error_code="TIMEOUT",
        max_attempts=3,
    )
    queue_before_record = seeded2["queue"].get(
        seeded2["claimed"]["queue_id"]
    )
    failed_receipt = receipts2.record_from_engine_result(
        failed_engine
    )
    failed_state = states2.apply_receipt(
        failed_receipt
    )
    require(
        failed_receipt["delivery_status"] == "MOCK_FAILED"
        and failed_receipt["execution_status"] == "FAILED"
        and failed_receipt["retryable"] is True
        and failed_receipt["error_code"] == "TIMEOUT"
        and failed_state["current_state"] == "MOCK_FAILED"
        and seeded2["queue"].get(
            seeded2["claimed"]["queue_id"]
        ) == queue_before_record,
        "PHASE3I_MOCK_FAILED_STATE_PASS",
    )

    # Conflicting canonical data under same idempotency key must fail closed.
    conflict = copy.deepcopy(success_engine)
    conflict["execution"]["result"]["provider_reference"] = (
        "mock-conflict://different"
    )
    require(
        expect_error(
            lambda: receipt_service.record_from_engine_result(
                conflict
            ),
            "DELIVERY_RECEIPT_ATTEMPT_IDEMPOTENCY_CONFLICT",
        ),
        "PHASE3I_ATTEMPT_IDEMPOTENCY_CONFLICT_FAIL_CLOSED_PASS",
    )

    # Channel mismatch.
    mismatch = copy.deepcopy(success_engine)
    mismatch["execution"]["result"]["channel"] = "FACEBOOK"
    require(
        expect_error(
            lambda: receipt_service.record_from_engine_result(
                mismatch
            ),
            "DELIVERY_RECEIPT_CHANNEL_MISMATCH",
        ),
        "PHASE3I_CHANNEL_MISMATCH_FAIL_CLOSED_PASS",
    )

    # Request/result idempotency mismatch.
    idem = copy.deepcopy(success_engine)
    idem["execution"]["result"]["idempotency_key"] = "a" * 64
    require(
        expect_error(
            lambda: receipt_service.record_from_engine_result(
                idem
            ),
            "DELIVERY_RECEIPT_IDEMPOTENCY_MISMATCH",
        ),
        "PHASE3I_IDEMPOTENCY_MISMATCH_FAIL_CLOSED_PASS",
    )

    # Network evidence is forbidden.
    networked = copy.deepcopy(success_engine)
    networked["execution"]["result"]["network_used"] = True
    require(
        expect_error(
            lambda: receipt_service.record_from_engine_result(
                networked
            ),
            "DELIVERY_RECEIPT_NETWORK_FORBIDDEN",
        ),
        "PHASE3I_NETWORK_FAIL_CLOSED_PASS",
    )

    # Provider reference required.
    no_provider = copy.deepcopy(success_engine)
    no_provider["execution"]["result"]["provider_reference"] = ""
    require(
        expect_error(
            lambda: receipt_service.record_from_engine_result(
                no_provider
            ),
            "DELIVERY_RECEIPT_PROVIDER_REFERENCE_REQUIRED",
        ),
        "PHASE3I_PROVIDER_REFERENCE_FAIL_CLOSED_PASS",
    )

    # Required identity.
    no_queue = copy.deepcopy(success_engine)
    no_queue["queue"]["queue_id"] = ""
    require(
        expect_error(
            lambda: receipt_service.record_from_engine_result(
                no_queue
            ),
            "DELIVERY_RECEIPT_QUEUE_ID_REQUIRED",
        ),
        "PHASE3I_REQUIRED_IDENTITY_FAIL_CLOSED_PASS",
    )

    # Secret-bearing fields must be rejected, not persisted.
    secret = copy.deepcopy(success_engine)
    secret["execution"]["request"]["metadata"] = {
        "authorization": "Bearer super-secret",
    }
    require(
        expect_error(
            lambda: receipt_service.record_from_engine_result(
                secret
            ),
            "DELIVERY_RECEIPT_SECRET_MATERIAL_FORBIDDEN",
        ),
        "PHASE3I_SECRET_MATERIAL_FAIL_CLOSED_PASS",
    )

    # Re-applying the latest accepted receipt preserves the current projection.
    projected_again = state_service.apply_receipt(
        repeated
    )
    require(
        projected_again["current_state"]
            == "MOCK_CONFIRMED"
        and projected_again["last_receipt_id"]
            == repeated["receipt_id"],
        "PHASE3I_LATEST_STATE_PROJECTION_PASS",
    )

    # Receipt immutability through service contract: no update/delete methods.
    require(
        not hasattr(receipt_service, "update_receipt")
        and not hasattr(receipt_service, "delete_receipt"),
        "PHASE3I_RECEIPT_IMMUTABILITY_PASS",
    )

    # Phase 3-H remains separate: no receipt table write until explicit call
    # was already proven; verify no engine dependency on Phase 3-I by source.
    engine_source = Path(
        __file__
    ).with_name(
        "publisher_execution_engine.py"
    ).read_text(
        encoding="utf-8",
        errors="replace",
    )
    require(
        "DeliveryReceiptService" not in engine_source
        and "PublishStateService" not in engine_source,
        "PHASE3I_PHASE3H_SEPARATION_PASS",
    )

    print("PHASE3I_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase3i_test.db"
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
            "PHASE3I_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE3I_DELIVERY_RECEIPT_PUBLISH_STATE_PASS = True"
    )


if __name__ == "__main__":
    if (
        len(sys.argv) >= 3
        and sys.argv[1] == "--worker"
    ):
        run_worker(sys.argv[2])
    else:
        run_parent()
