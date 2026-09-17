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


def prepare_failed_recoverable(store, queue_id):
    from phase3j_test import (
        seed_queue,
        result_adapter,
        make_execution_service,
    )
    from publisher_execution_engine import PublisherExecutionEngine
    from publishing_retry_coordinator import PublishingRetryCoordinator

    seeded = seed_queue(
        store,
        queue_id=queue_id,
        max_attempts=3,
    )
    execution = make_execution_service(
        store,
        result_adapter(
            status="FAILED",
            retryable=False,
            error_code="PROVIDER_ERROR",
        ),
    )
    engine = PublisherExecutionEngine(
        store,
        execution_service=execution,
    )
    result = PublishingRetryCoordinator(
        store,
        execution_engine=engine,
    ).run_next_due(
        worker_id="10",
        now=BASE_NOW,
    )
    if result["queue"]["status"] != "RETRY_WAIT":
        raise AssertionError(
            "PHASE3K_PREPARE_RETRY_WAIT_FAILED"
        )

    # Operator-classified FAILED state with remaining budget.
    with store._connect() as conn:
        conn.execute(
            """
            UPDATE marketing_publish_queue
            SET status = 'FAILED',
                last_error = 'PHASE3K_SIMULATED_TERMINAL'
            WHERE queue_id = ?
            """,
            (queue_id,),
        )
        conn.commit()
    return seeded


def run_worker(db_path):
    from memory_store import MemoryStore
    from publishing_dashboard_service import (
        PublishingDashboardService,
    )
    from publishing_recovery_coordinator import (
        PublishingRecoveryCoordinator,
    )

    store = MemoryStore(db_path)
    seeded = prepare_failed_recoverable(
        store,
        "QUEUE_PHASE3K_001",
    )

    # Build recovery history, then put the same safe item back into FAILED
    # to verify dashboard recovery eligibility and history together.
    recovery = PublishingRecoveryCoordinator(store)
    recovered = recovery.recover_failed(
        seeded["item"]["queue_id"],
        approved_by="CEO",
        approval_note="Phase 3-K operator-reviewed recovery.",
        now=BASE_NOW,
        retry_delay_seconds=1,
    )
    require(
        recovered["queue"]["status"] == "RETRY_WAIT",
        "PHASE3K_PREP_RECOVERY_HISTORY_PASS",
    )
    with store._connect() as conn:
        conn.execute(
            """
            UPDATE marketing_publish_queue
            SET status = 'FAILED',
                last_error = 'PHASE3K_REOPENED_FOR_DASHBOARD_TEST'
            WHERE queue_id = ?
            """,
            (seeded["item"]["queue_id"],),
        )
        conn.commit()

    service = PublishingDashboardService(store)
    dashboard = service.build_dashboard()

    require(
        dashboard["overview"]["FAILED"] == 1
        and dashboard["overview"]["MOCK_FAILED"] == 1,
        "PHASE3K_KPI_AGGREGATION_PASS",
    )

    row = dashboard["queue"][0]
    require(
        row["queue_id"] == seeded["item"]["queue_id"]
        and row["channel"] == "INSTAGRAM"
        and row["status"] == "FAILED"
        and row["publish_state"] == "MOCK_FAILED"
        and row["recovery_eligible"] is True
        and row["recovery_block_reason"] == "",
        "PHASE3K_QUEUE_STATE_PROJECTION_PASS",
    )

    require(
        len(dashboard["receipts"]) == 1
        and dashboard["receipts"][0]["delivery_status"]
            == "MOCK_FAILED",
        "PHASE3K_RECEIPT_READ_MODEL_PASS",
    )

    require(
        len(dashboard["recoveries"]) >= 1
        and dashboard["recoveries"][0]["entity_type"]
            == "PUBLISH_QUEUE"
        and "before_snapshot" not in dashboard["recoveries"][0]
        and "after_snapshot" not in dashboard["recoveries"][0],
        "PHASE3K_RECOVERY_HISTORY_PASS",
    )

    lowered = str(dashboard).lower()
    require(
        "access_token" not in lowered
        and "refresh_token" not in lowered
        and "private_key" not in lowered
        and "authorization" not in lowered
        and "credential-ref://" not in lowered,
        "PHASE3K_SAFE_READ_MODEL_PASS",
    )

    # API runtime checks when Flask is installed (the user's production
    # environment is Flask-capable). Source-level contract checks below
    # always run so isolated build environments without Flask remain valid.
    import importlib.util
    if importlib.util.find_spec("flask") is not None:
        import api as api_module
        original_store = api_module.memory_store
        try:
            api_module.memory_store = store
            client = api_module.app.test_client()

            response = client.get(
                "/api/publishing/dashboard"
            )
            body = response.get_json()
            require(
                response.status_code == 200
                and body["ok"] is True
                and body["overview"]["FAILED"] == 1
                and body["queue"][0]["recovery_eligible"] is True,
                "PHASE3K_DASHBOARD_API_PASS",
            )

            response = client.post(
                "/api/publishing/queue/"
                + seeded["item"]["queue_id"]
                + "/recover",
                json={
                    "approved_by": "",
                    "approval_note": "Approved",
                },
            )
            body = response.get_json()
            require(
                response.status_code == 400
                and body["ok"] is False
                and body["error"]
                    == "PUBLISH_RECOVERY_APPROVED_BY_REQUIRED",
                "PHASE3K_RECOVERY_API_APPROVER_REQUIRED_PASS",
            )

            response = client.post(
                "/api/publishing/queue/"
                + seeded["item"]["queue_id"]
                + "/recover",
                json={
                    "approved_by": "CEO",
                    "approval_note": "",
                },
            )
            body = response.get_json()
            require(
                response.status_code == 400
                and body["ok"] is False
                and body["error"]
                    == "PUBLISH_RECOVERY_APPROVAL_NOTE_REQUIRED",
                "PHASE3K_RECOVERY_API_NOTE_REQUIRED_PASS",
            )

            response = client.post(
                "/api/publishing/queue/"
                + seeded["item"]["queue_id"]
                + "/recover",
                json={
                    "approved_by": "CEO",
                    "approval_note": "Approved from Phase 3-K Dashboard.",
                },
            )
            body = response.get_json()
            require(
                response.status_code == 200
                and body["ok"] is True
                and body["queue"]["status"] == "RETRY_WAIT",
                "PHASE3K_RECOVERY_API_SUCCESS_PASS",
            )

            response = client.post(
                "/api/publishing/queue/QUEUE_DOES_NOT_EXIST/recover",
                json={
                    "approved_by": "CEO",
                    "approval_note": "Approved.",
                },
            )
            body = response.get_json()
            require(
                response.status_code == 404
                and body["ok"] is False
                and body["error"] == "PUBLISH_QUEUE_NOT_FOUND",
                "PHASE3K_RECOVERY_API_NOT_FOUND_PASS",
            )
        finally:
            api_module.memory_store = original_store
    else:
        print("PHASE3K_FLASK_RUNTIME_API_CHECK_SKIPPED = True")

    # UI/source checks follow the existing single-file workspace pattern:
    # workspace.html owns active dashboard JavaScript; workspace.js is legacy.
    workspace = (
        (Path(__file__).resolve().parents[2] / "workspace.html")
        .read_text(encoding="utf-8")
    )
    api_source = (
        (Path(__file__).resolve().parents[2] / "api.py")
        .read_text(encoding="utf-8")
    )

    require(
        "'/api/publishing/dashboard'" in api_source
        and "'/api/publishing/queue/<queue_id>/recover'" in api_source
        and "PublishingDashboardService" in api_source
        and "PublishingRecoveryCoordinator" in api_source
        and ".recover_failed(" in api_source,
        "PHASE3K_API_SOURCE_CONTRACT_PASS",
    )

    require(
        'id="publishing-dashboard-overlay"' in workspace
        and "Publishing Operations" in workspace
        and "openPublishingDashboard()" in workspace,
        "PHASE3K_PUBLISHING_TAB_PASS",
    )
    require(
        "publishing-kpi-scheduled" in workspace
        and "publishing-kpi-failed" in workspace
        and "publishing-kpi-mock-confirmed" in workspace
        and "publishing-kpi-mock-failed" in workspace,
        "PHASE3K_OVERVIEW_KPI_UI_PASS",
    )
    require(
        "publishing-queue-body" in workspace
        and "publishing-receipt-body" in workspace
        and "publishing-recovery-history-body" in workspace,
        "PHASE3K_TABLE_SECTIONS_UI_PASS",
    )
    require(
        'id="publishing-recovery-modal"' in workspace
        and 'id="publishing-recovery-approved-by"' in workspace
        and 'id="publishing-recovery-note"' in workspace
        and "Manual Recovery" in workspace,
        "PHASE3K_MANUAL_RECOVERY_MODAL_PASS",
    )
    require(
        "refreshPublishingDashboard()" in workspace
        and "publishingDashboardFresh" in workspace
        and "publishingRecoverySubmitting" in workspace,
        "PHASE3K_REFRESH_SAFETY_UI_PASS",
    )
    require(
        "This action does not publish content." in workspace
        and "MOCK_CONFIRMED" in workspace
        and "real external publication" in workspace,
        "PHASE3K_MOCK_STATE_DISCLAIMER_PASS",
    )
    require(
        "/api/publishing/dashboard" in workspace
        and "/api/publishing/queue/" in workspace
        and "/recover" in workspace,
        "PHASE3K_UI_API_BINDING_PASS",
    )

    # No new Phase 3-K command route for direct publishing/retry/execution.
    forbidden_routes = [
        "/api/publishing/publish",
        "/api/publishing/retry",
        "/api/publishing/execute",
        "/api/publishing/dispatch",
        "/api/publishing/claim",
    ]
    require(
        all(route not in api_source for route in forbidden_routes),
        "PHASE3K_FORBIDDEN_COMMAND_ROUTES_ABSENT_PASS",
    )

    print("PHASE3K_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase3k_test.db"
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
            "PHASE3K_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE3K_PUBLISHING_DASHBOARD_PASS = True"
    )


if __name__ == "__main__":
    if (
        len(sys.argv) >= 3
        and sys.argv[1] == "--worker"
    ):
        run_worker(sys.argv[2])
    else:
        run_parent()
