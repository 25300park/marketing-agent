# VCL04C_B10_B2_PHASE2_TEST_IMPORT_COMPAT
import sys as _vcl04c_sys
from pathlib import Path as _Vcl04cPath
_vcl04c_phase2_dir = str(
    _Vcl04cPath(__file__).resolve().parents[1] / "phase02"
)
if _vcl04c_phase2_dir not in _vcl04c_sys.path:
    _vcl04c_sys.path.insert(0, _vcl04c_phase2_dir)
# -*- coding: utf-8 -*-
"""Phase 3-L NO_NETWORK Publishing end-to-end validation.

Test-only phase. Uses isolated temporary SQLite databases and existing
Phase 3-A through Phase 3-K production services without modifying them.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

BASE_NOW = "2026-08-15T01:00:00+00:00"
RETRY_DUE = "2026-08-15T01:01:00+00:00"
RECOVERY_DUE = "2026-08-15T01:02:00+00:00"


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


def ensure_isolated_db(db_path):
    path = Path(db_path).resolve()
    repo_db = Path(__file__).resolve().with_name(
        "marketing_agent_memory.db"
    ).resolve()
    require(
        path.name != "marketing_agent_memory.db"
        and path != repo_db,
        "PHASE3L_PRODUCTION_DB_UNTOUCHED_PASS",
    )


def create_channel_queue(store, *, channel, suffix, max_attempts=3):
    from phase2i_test import prepare_approved_content, prepare_ready_asset
    from publisher_job_service import PublisherJobService
    from publish_queue_service import PublishQueueService

    content_id, approval, ceo = prepare_approved_content(store)
    asset_ids = []
    if channel == "INSTAGRAM":
        asset = prepare_ready_asset(store, content_id)
        asset_ids = [asset["asset_id"]]

    publisher = PublisherJobService(store)
    payload = {
        "job_id": f"PUB_PHASE3L_{suffix}",
        "channel": channel,
        "target_ref": f"MRHOMES_{channel}_{suffix}",
    }
    if asset_ids:
        payload["asset_ids"] = asset_ids

    job = publisher.create_job(
        approval["approval_id"],
        payload,
    )
    job = publisher.mark_preview_ready(job["job_id"])

    queue = PublishQueueService(store)
    item = queue.enqueue(
        job["job_id"],
        {
            "queue_id": f"QUEUE_PHASE3L_{suffix}",
            "scheduled_for": BASE_NOW,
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


def assert_success_chain(store, seeded, channel, marker):
    from publishing_retry_coordinator import PublishingRetryCoordinator
    from delivery_receipt_service import DeliveryReceiptService
    from publish_state_service import PublishStateService
    from publishing_dashboard_service import PublishingDashboardService

    outcome = PublishingRetryCoordinator(store).run_next_due(
        worker_id="10",
        now=BASE_NOW,
    )

    require(outcome is not None, marker + "_OUTCOME_PRESENT")
    require(
        outcome["ok"] is True
        and outcome["queue"]["status"] == "DISPATCHED"
        and outcome["engine_result"]["final_queue_status"] == "DISPATCHED"
        and outcome["engine_result"]["execution"]["result"]["status"] == "SUCCESS"
        and outcome["engine_result"]["execution"]["result"]["channel"] == channel
        and outcome["network_used"] is False
        and outcome["engine_result"]["network_used"] is False,
        marker + "_EXECUTION_CHAIN",
    )

    receipts = DeliveryReceiptService(store).list_receipts(
        queue_id=seeded["item"]["queue_id"]
    )
    state = PublishStateService(store).get_state(
        queue_id=seeded["item"]["queue_id"]
    )
    dashboard = PublishingDashboardService(store).build_dashboard()
    rows = [
        row for row in dashboard["queue"]
        if row["queue_id"] == seeded["item"]["queue_id"]
    ]

    require(
        len(receipts) == 1
        and receipts[0]["delivery_status"] == "MOCK_CONFIRMED"
        and receipts[0]["network_used"] is False
        and state is not None
        and state["current_state"] == "MOCK_CONFIRMED"
        and len(rows) == 1
        and rows[0]["channel"] == channel
        and rows[0]["status"] == "DISPATCHED"
        and rows[0]["publish_state"] == "MOCK_CONFIRMED"
        and dashboard["overview"]["MOCK_CONFIRMED"] == 1,
        marker,
    )


def run_success_scenario(base_dir, channel, suffix, marker):
    from memory_store import MemoryStore

    db_path = Path(base_dir) / f"phase3l_{suffix.lower()}.db"
    ensure_isolated_db(db_path)
    store = MemoryStore(str(db_path))
    seeded = create_channel_queue(
        store,
        channel=channel,
        suffix=suffix,
    )
    assert_success_chain(store, seeded, channel, marker)


def sequence_adapter(results):
    from publisher_adapter import PublisherAdapter
    from src.foundations.publishing_contracts import EXECUTION_MODE_NO_NETWORK

    class SequenceInstagramAdapter(PublisherAdapter):
        adapter_id = "PHASE3L_SEQUENCE_INSTAGRAM"
        channel = "INSTAGRAM"
        execution_mode = EXECUTION_MODE_NO_NETWORK

        def __init__(self):
            self._results = list(results)
            self.calls = 0

        def capabilities(self):
            return {
                "adapter_id": self.adapter_id,
                "channel": self.channel,
                "execution_mode": self.execution_mode,
                "mock_only": True,
                "network_allowed": False,
            }

        def execute(self, request):
            index = min(self.calls, len(self._results) - 1)
            spec = self._results[index]
            self.calls += 1
            return {
                "request_id": request["request_id"],
                "adapter_id": self.adapter_id,
                "channel": request["channel"],
                "status": spec["status"],
                "execution_mode": EXECUTION_MODE_NO_NETWORK,
                "idempotency_key": request["idempotency_key"],
                "provider_reference": (
                    "mock-phase3l-instagram://"
                    + request["idempotency_key"]
                ),
                "message": spec["message"],
                "error_code": spec["error_code"],
                "retryable": spec["retryable"],
                # Deterministic per result so conflicting evidence is visible.
                "executed_at": spec["executed_at"],
                "network_used": False,
            }

    return SequenceInstagramAdapter()


def build_retry_with_adapter(store, adapter):
    from publisher_adapter_registry import PublisherAdapterRegistry
    from publishing_execution_service import PublishingExecutionService
    from publisher_execution_engine import PublisherExecutionEngine
    from publishing_retry_coordinator import PublishingRetryCoordinator

    registry = PublisherAdapterRegistry()
    registry.register(adapter)
    execution = PublishingExecutionService(store, registry=registry)
    engine = PublisherExecutionEngine(store, execution_service=execution)
    return PublishingRetryCoordinator(store, execution_engine=engine)


def run_instagram_failure_recovery(base_dir):
    from memory_store import MemoryStore
    from delivery_receipt_service import DeliveryReceiptService
    from publish_state_service import PublishStateService
    from publishing_recovery_coordinator import PublishingRecoveryCoordinator
    from publishing_dashboard_service import PublishingDashboardService

    db_path = Path(base_dir) / "phase3l_instagram_recovery.db"
    ensure_isolated_db(db_path)
    store = MemoryStore(str(db_path))
    seeded = create_channel_queue(
        store,
        channel="INSTAGRAM",
        suffix="INSTAGRAM_RECOVERY",
        max_attempts=2,
    )

    adapter = sequence_adapter([
        {
            "status": "FAILED",
            "retryable": True,
            "error_code": "TIMEOUT",
            "message": "first retryable failure",
            "executed_at": "2026-08-15T01:00:00+00:00",
        },
        {
            "status": "FAILED",
            "retryable": False,
            "error_code": "PROVIDER_ERROR",
            "message": "second terminal failure",
            "executed_at": "2026-08-15T01:01:00+00:00",
        },
        {
            "status": "SUCCESS",
            "retryable": False,
            "error_code": "",
            "message": "recovered success",
            "executed_at": "2026-08-15T01:02:00+00:00",
        },
    ])
    retry = build_retry_with_adapter(store, adapter)

    first = retry.run_next_due(
        worker_id="10",
        now=BASE_NOW,
        retry_delay_seconds=60,
    )
    require(
        first["ok"] is False
        and first["queue"]["status"] == "RETRY_WAIT"
        and first["queue"]["attempt_count"] == 1
        and first["receipt"]["delivery_status"] == "MOCK_FAILED"
        and first["publish_state"]["current_state"] == "MOCK_FAILED"
        and first["network_used"] is False,
        "PHASE3L_INSTAGRAM_RETRYABLE_FAILURE_PASS",
    )

    require(
        retry.run_next_due(
            worker_id="10",
            now="2026-08-15T01:00:30+00:00",
            retry_delay_seconds=60,
        ) is None,
        "PHASE3L_INSTAGRAM_NOT_DUE_PASS",
    )

    second = retry.run_next_due(
        worker_id="10",
        now=RETRY_DUE,
        retry_delay_seconds=60,
    )
    require(
        second["queue"]["status"] == "FAILED"
        and second["queue"]["attempt_count"] == 2
        and second["network_used"] is False,
        "PHASE3L_INSTAGRAM_TERMINAL_FAILED_PASS",
    )
    require(
        retry.run_next_due(worker_id="10", now=RECOVERY_DUE) is None,
        "PHASE3L_INSTAGRAM_FAILED_NOT_AUTO_RETRIED_PASS",
    )

    receipts_before = DeliveryReceiptService(store).list_receipts(
        queue_id=seeded["item"]["queue_id"]
    )
    require(
        len(receipts_before) >= 1,
        "PHASE3L_INSTAGRAM_EVIDENCE_PRESERVED_BEFORE_RECOVERY_PASS",
    )

    recovery = PublishingRecoveryCoordinator(store)
    require(
        expect_error(
            lambda: recovery.recover_failed(
                seeded["item"]["queue_id"],
                approved_by="",
                approval_note="Approved",
                now=RECOVERY_DUE,
            ),
            "PUBLISH_RECOVERY_APPROVED_BY_REQUIRED",
        ),
        "PHASE3L_INSTAGRAM_RECOVERY_APPROVER_GATE_PASS",
    )
    require(
        expect_error(
            lambda: recovery.recover_failed(
                seeded["item"]["queue_id"],
                approved_by="CEO",
                approval_note="",
                now=RECOVERY_DUE,
            ),
            "PUBLISH_RECOVERY_APPROVAL_NOTE_REQUIRED",
        ),
        "PHASE3L_INSTAGRAM_RECOVERY_NOTE_GATE_PASS",
    )

    # Approved Phase 3-L design requires a terminal FAILED item to be
    # manually recoverable while preserving attempt history. This call is
    # intentionally through the public Phase 3-J coordinator and must pass
    # for the E2E contract to be coherent.
    recovered = recovery.recover_failed(
        seeded["item"]["queue_id"],
        approved_by="CEO",
        approval_note="Phase 3-L terminal failure reviewed for recovery.",
        now=RECOVERY_DUE,
        retry_delay_seconds=1,
    )
    require(
        recovered["queue"]["status"] == "RETRY_WAIT"
        and recovered["queue"]["attempt_count"] == 2
        and recovered["queue"]["max_attempts"] == 3,
        "PHASE3L_INSTAGRAM_MANUAL_RECOVERY_PASS",
    )

    final_retry = build_retry_with_adapter(store, adapter)
    final = final_retry.run_next_due(
        worker_id="10",
        now="2026-08-15T01:02:01+00:00",
        retry_delay_seconds=60,
    )
    require(
        final["ok"] is True
        and final["queue"]["status"] == "DISPATCHED"
        and final["publish_state"]["current_state"] == "MOCK_CONFIRMED"
        and final["network_used"] is False,
        "PHASE3L_INSTAGRAM_RECOVERED_SUCCESS_PASS",
    )

    receipts_after = DeliveryReceiptService(store).list_receipts(
        queue_id=seeded["item"]["queue_id"]
    )
    dashboard = PublishingDashboardService(store).build_dashboard()
    row = next(
        x for x in dashboard["queue"]
        if x["queue_id"] == seeded["item"]["queue_id"]
    )
    state = PublishStateService(store).get_state(
        queue_id=seeded["item"]["queue_id"]
    )
    require(
        len(receipts_after) == 3
        and len({r["execution_attempt_key"] for r in receipts_after}) == 3
        and len({r["idempotency_key"] for r in receipts_after}) == 1
        and final["queue"]["attempt_count"] == 3
        and final["queue"]["max_attempts"] == 3
        and row["status"] == "DISPATCHED"
        and row["publish_state"] == "MOCK_CONFIRMED"
        and state["current_state"] == "MOCK_CONFIRMED",
        "PHASE3L_INSTAGRAM_FAILURE_RECOVERY_E2E_PASS",
    )


def run_worker(base_dir):
    run_success_scenario(
        base_dir,
        "WORDPRESS",
        "WORDPRESS",
        "PHASE3L_WORDPRESS_E2E_PASS",
    )
    run_success_scenario(
        base_dir,
        "FACEBOOK",
        "FACEBOOK",
        "PHASE3L_FACEBOOK_E2E_PASS",
    )
    run_success_scenario(
        base_dir,
        "INSTAGRAM",
        "INSTAGRAM",
        "PHASE3L_INSTAGRAM_E2E_PASS",
    )
    run_success_scenario(
        base_dir,
        "TELEGRAM",
        "TELEGRAM",
        "PHASE3L_TELEGRAM_E2E_PASS",
    )
    run_instagram_failure_recovery(base_dir)
    print("PHASE3L_WORKER_PASS = True")


def run_parent():
    source = Path(__file__).read_text(encoding="utf-8").lower()
    forbidden_values = (
        "graph" + ".facebook.com",
        "api" + ".telegram.org",
        "instagram" + ".com/",
        "wordpress" + ".com/wp-json",
        "import " + "requests",
        "import " + "httpx",
        "authorization" + ": bearer",
        "private" + "_key",
        "access" + "_token",
        "refresh" + "_token",
    )
    for forbidden in forbidden_values:
        require(
            forbidden not in source,
            "PHASE3L_SOURCE_SAFETY_" + forbidden.upper().replace("/", "_").replace(" ", "_").replace(":", "_").replace(".", "_") + "_PASS",
        )

    with tempfile.TemporaryDirectory() as temp_dir:
        result = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--worker",
                temp_dir,
            ],
            text=True,
            capture_output=True,
        )
        if result.stdout:
            print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr)
        require(
            result.returncode == 0,
            "PHASE3L_WINDOWS_DB_CLEANUP_PASS",
        )

    print("PHASE3L_NO_NETWORK_PUBLISHING_E2E_PASS = True")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--worker":
        run_worker(sys.argv[2])
    else:
        run_parent()
