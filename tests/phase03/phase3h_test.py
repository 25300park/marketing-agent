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


def make_queue(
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


def make_result_adapter(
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

    class ResultAdapter(PublisherAdapter):
        adapter_id = (
            "PHASE3H_RESULT_"
            + status
        )
        channel = "INSTAGRAM"
        execution_mode = (
            EXECUTION_MODE_NO_NETWORK
        )

        def capabilities(self):
            return {
                "adapter_id": self.adapter_id,
                "channel": self.channel,
                "execution_mode":
                    self.execution_mode,
                "mock_only": True,
                "network_allowed": False,
            }

        def execute(self, request):
            return {
                "request_id":
                    request["request_id"],
                "adapter_id":
                    self.adapter_id,
                "channel":
                    request["channel"],
                "status": status,
                "execution_mode":
                    EXECUTION_MODE_NO_NETWORK,
                "idempotency_key":
                    request["idempotency_key"],
                "provider_reference":
                    (
                        "mock-phase3h://"
                        + request[
                            "idempotency_key"
                        ]
                    ),
                "message":
                    "PHASE3H_TEST_RESULT",
                "error_code":
                    error_code,
                "retryable":
                    retryable,
                "executed_at":
                    utc_now(),
                "network_used":
                    False,
            }

    return ResultAdapter()


def run_worker(db_path):
    from memory_store import MemoryStore
    from publisher_execution_engine import (
        PublisherExecutionEngine,
    )
    from publishing_execution_service import (
        PublishingExecutionService,
    )
    from publisher_adapter_registry import (
        PublisherAdapterRegistry,
    )

    # Success: valid Agent 10 claim must dispatch.
    store = MemoryStore(db_path)
    s = make_queue(
        store,
        queue_id="QUEUE_PHASE3H_SUCCESS",
    )
    engine = PublisherExecutionEngine(store)
    result = engine.execute_claimed(
        s["claimed"]["queue_id"],
        s["claimed"]["claim_token"],
        metadata={"phase": "3H"},
        now=BASE_NOW,
    )
    require(
        result["ok"] is True
        and result["final_queue_status"]
            == "DISPATCHED"
        and result["queue"]["status"]
            == "DISPATCHED"
        and result["execution"]["result"][
            "status"
        ] == "SUCCESS"
        and result["network_used"] is False,
        "PHASE3H_SUCCESS_DISPATCH_PASS",
    )

    # Already dispatched is not a valid active claim.
    before = s["queue"].get(
        s["claimed"]["queue_id"]
    )
    require(
        expect_error(
            lambda: engine.execute_claimed(
                s["claimed"]["queue_id"],
                s["claimed"]["claim_token"],
            ),
            "PUBLISH_QUEUE_NOT_CLAIMED",
        )
        and s["queue"].get(
            s["claimed"]["queue_id"]
        ) == before,
        "PHASE3H_NOT_CLAIMED_NO_MUTATION_PASS",
    )

    # Wrong token must not mutate a valid claim.
    db2 = str(
        Path(db_path).with_name(
            "phase3h_token.db"
        )
    )
    store2 = MemoryStore(db2)
    t = make_queue(
        store2,
        queue_id="QUEUE_PHASE3H_TOKEN",
    )
    engine2 = PublisherExecutionEngine(store2)
    before = t["queue"].get(
        t["claimed"]["queue_id"]
    )
    require(
        expect_error(
            lambda: engine2.execute_claimed(
                t["claimed"]["queue_id"],
                "WRONG_TOKEN",
            ),
            "PUBLISH_QUEUE_CLAIM_TOKEN_INVALID",
        )
        and t["queue"].get(
            t["claimed"]["queue_id"]
        ) == before,
        "PHASE3H_CLAIM_TOKEN_NO_MUTATION_PASS",
    )

    # Wrong claimed_by must not mutate the Queue.
    db3 = str(
        Path(db_path).with_name(
            "phase3h_authority.db"
        )
    )
    store3 = MemoryStore(db3)
    a = make_queue(
        store3,
        queue_id="QUEUE_PHASE3H_AUTHORITY",
    )
    with store3._connect() as conn:
        conn.execute(
            """
            UPDATE marketing_publish_queue
            SET claimed_by = '09'
            WHERE queue_id = ?
            """,
            (
                a["claimed"]["queue_id"],
            ),
        )
        conn.commit()
    engine3 = PublisherExecutionEngine(store3)
    before = a["queue"].get(
        a["claimed"]["queue_id"]
    )
    require(
        expect_error(
            lambda: engine3.execute_claimed(
                a["claimed"]["queue_id"],
                a["claimed"]["claim_token"],
            ),
            "PUBLISH_QUEUE_AGENT10_REQUIRED",
        )
        and a["queue"].get(
            a["claimed"]["queue_id"]
        ) == before,
        "PHASE3H_AGENT10_AUTHORITY_NO_MUTATION_PASS",
    )

    # Valid claim + CEO revoke => downstream failure completion,
    # never stranded CLAIMED.
    db4 = str(
        Path(db_path).with_name(
            "phase3h_revoke.db"
        )
    )
    store4 = MemoryStore(db4)
    r = make_queue(
        store4,
        queue_id="QUEUE_PHASE3H_REVOKE",
    )
    r["ceo"].revoke(
        r["approval"]["approval_id"],
        note="Phase 3-H revoke test.",
        actor="CEO",
    )
    engine4 = PublisherExecutionEngine(store4)
    failed = engine4.execute_claimed(
        r["claimed"]["queue_id"],
        r["claimed"]["claim_token"],
        now=BASE_NOW,
    )
    require(
        failed["ok"] is False
        and failed["final_queue_status"]
            in {"RETRY_WAIT", "FAILED"}
        and failed["queue"]["status"]
            != "CLAIMED"
        and failed["network_used"] is False,
        "PHASE3H_DOWNSTREAM_REVALIDATION_COMPLETION_PASS",
    )

    # Retryable canonical adapter failure.
    db5 = str(
        Path(db_path).with_name(
            "phase3h_retryable.db"
        )
    )
    store5 = MemoryStore(db5)
    q5 = make_queue(
        store5,
        queue_id="QUEUE_PHASE3H_RETRYABLE",
        max_attempts=3,
    )
    reg5 = PublisherAdapterRegistry()
    reg5.register(
        make_result_adapter(
            status="FAILED",
            retryable=True,
            error_code="TIMEOUT",
        )
    )
    exec5 = PublishingExecutionService(
        store5,
        registry=reg5,
    )
    engine5 = PublisherExecutionEngine(
        store5,
        execution_service=exec5,
    )
    retryable = engine5.execute_claimed(
        q5["claimed"]["queue_id"],
        q5["claimed"]["claim_token"],
        retry_delay_seconds=60,
        now=BASE_NOW,
    )
    require(
        retryable["ok"] is False
        and retryable["retryable"] is True
        and retryable["error_code"]
            == "TIMEOUT"
        and retryable["final_queue_status"]
            == "RETRY_WAIT"
        and retryable["queue"]["status"]
            == "RETRY_WAIT",
        "PHASE3H_RETRYABLE_FAILURE_PASS",
    )

    # Non-retryable failure with max_attempts=1 => FAILED.
    db6 = str(
        Path(db_path).with_name(
            "phase3h_terminal.db"
        )
    )
    store6 = MemoryStore(db6)
    q6 = make_queue(
        store6,
        queue_id="QUEUE_PHASE3H_TERMINAL",
        max_attempts=1,
    )
    reg6 = PublisherAdapterRegistry()
    reg6.register(
        make_result_adapter(
            status="BLOCKED",
            retryable=False,
            error_code="AUTHORIZATION_INVALID",
        )
    )
    exec6 = PublishingExecutionService(
        store6,
        registry=reg6,
    )
    engine6 = PublisherExecutionEngine(
        store6,
        execution_service=exec6,
    )
    terminal = engine6.execute_claimed(
        q6["claimed"]["queue_id"],
        q6["claimed"]["claim_token"],
        now=BASE_NOW,
    )
    require(
        terminal["ok"] is False
        and terminal["retryable"] is False
        and terminal["error_code"]
            == "AUTHORIZATION_INVALID"
        and terminal["final_queue_status"]
            == "FAILED"
        and terminal["queue"]["status"]
            == "FAILED",
        "PHASE3H_TERMINAL_FAILURE_PASS",
    )

    # Phase 3-H must remain independent from Phase 3-I delivery services.
    # Later phases may legitimately add delivery tables to MemoryStore.
    engine_source = Path(
        __file__
    ).with_name(
        "publisher_execution_engine.py"
    ).read_text(
        encoding="utf-8",
        errors="replace",
    )
    require(
        "DeliveryReceiptService"
            not in engine_source
        and "PublishStateService"
            not in engine_source
        and "marketing_delivery_receipts"
            not in engine_source
        and "marketing_publish_states"
            not in engine_source,
        "PHASE3H_NO_DELIVERY_STATE_PASS",
    )

    # Raw credential ref name must not leak from successful result.
    db7 = str(
        Path(db_path).with_name(
            "phase3h_credential.db"
        )
    )
    store7 = MemoryStore(db7)
    c = make_queue(
        store7,
        queue_id="QUEUE_PHASE3H_CREDENTIAL",
    )
    engine7 = PublisherExecutionEngine(store7)
    credential_result = engine7.execute_claimed(
        c["claimed"]["queue_id"],
        c["claimed"]["claim_token"],
        credential_ref=(
            "credential-ref://instagram/"
            "phase3h-secret-name"
        ),
        credential_metadata={
            "channel": "INSTAGRAM",
            "credential_type":
                "IG_USER_TOKEN_REF",
            "scopes": [
                "instagram_content_publish",
            ],
            "expires_at":
                "2099-12-31T23:59:59+00:00",
            "rotation_status": "ACTIVE",
            "label": "Phase3H Instagram",
        },
        now=BASE_NOW,
    )
    require(
        credential_result["ok"] is True
        and "phase3h-secret-name"
            not in str(credential_result),
        "PHASE3H_CREDENTIAL_REDACTION_PASS",
    )

    print("PHASE3H_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = (
            Path(temp_dir)
            / "phase3h_test.db"
        )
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
            "PHASE3H_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE3H_PUBLISHER_EXECUTION_ENGINE_PASS = True"
    )


if __name__ == "__main__":
    if (
        len(sys.argv) >= 3
        and sys.argv[1] == "--worker"
    ):
        run_worker(sys.argv[2])
    else:
        run_parent()
