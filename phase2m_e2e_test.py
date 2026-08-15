# -*- coding: utf-8 -*-
import subprocess
import sys
import tempfile
from pathlib import Path


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= True")


def run_worker(db_path):
    from memory_store import MemoryStore
    from production_workflow_e2e import (
        ProductionWorkflowE2E,
    )

    store = MemoryStore(db_path)
    result = ProductionWorkflowE2E(store).run()

    happy = result["happy_path"]
    gates = result["fail_closed"]
    persistence = result["persistence"]

    require(
        happy["campaign_created"]
        and happy["brief_ready"]
        and happy["content_review_ready"],
        "PHASE2M_CAMPAIGN_TO_CONTENT_PASS",
    )

    require(
        happy["creative_asset_ready"],
        "PHASE2M_CREATIVE_ASSET_PASS",
    )

    require(
        happy["fact_binding_ready"],
        "PHASE2M_FACT_BINDING_PASS",
    )

    require(
        happy["qa_status"] == "PASS",
        "PHASE2M_QA_PASS",
    )

    require(
        happy["ceo_status"] == "APPROVED",
        "PHASE2M_CEO_APPROVAL_PASS",
    )

    require(
        happy["publisher_status"] == "PREVIEW_READY",
        "PHASE2M_PUBLISHER_JOB_PASS",
    )

    require(
        happy["queue_status"] == "DISPATCHED",
        "PHASE2M_QUEUE_DISPATCH_PASS",
    )

    require(
        happy["audit_count"] >= 1,
        "PHASE2M_AUDIT_PASS",
    )

    require(
        happy["dashboard_stage"] == "DISPATCHED",
        "PHASE2M_DASHBOARD_PASS",
    )

    require(
        gates["qa_fail_closed"]
        == "CEO_APPROVAL_REQUIRES_QA_PASS",
        "PHASE2M_QA_FAIL_CLOSED_PASS",
    )

    require(
        gates["ceo_revoke_fail_closed"]
        == "PUBLISHER_JOB_REQUIRES_APPROVED_CEO",
        "PHASE2M_CEO_REVOKE_FAIL_CLOSED_PASS",
    )

    require(
        gates["evidence_drift_fail_closed"]
        == "CEO_EVIDENCE_CHANGED",
        "PHASE2M_EVIDENCE_DRIFT_FAIL_CLOSED_PASS",
    )

    require(
        gates["asset_drift_fail_closed"]
        == "PUBLISHER_ASSET_NOT_READY",
        "PHASE2M_ASSET_DRIFT_FAIL_CLOSED_PASS",
    )

    require(
        gates["agent10_authority_gate"]
        == "PUBLISH_QUEUE_AGENT10_REQUIRED",
        "PHASE2M_AGENT10_AUTHORITY_PASS",
    )

    require(
        gates["recovery_revalidation"]
        == "PUBLISHER_JOB_REQUIRES_APPROVED_CEO",
        "PHASE2M_RECOVERY_REVALIDATION_PASS",
    )

    # Reopen the same DB with a fresh store instance.
    reopened = MemoryStore(db_path)
    from campaign_dashboard_service import (
        CampaignDashboardService,
    )
    from workflow_audit_recovery_service import (
        WorkflowAuditRecoveryService,
    )
    from publish_queue_service import (
        PublishQueueService,
    )

    dashboard = CampaignDashboardService(
        reopened
    ).build_campaign_snapshot(
        persistence["campaign_id"]
    )
    history = WorkflowAuditRecoveryService(
        reopened
    ).build_operational_history(
        persistence["campaign_id"]
    )
    queue = PublishQueueService(
        reopened
    ).get(
        persistence["queue_id"]
    )

    require(
        dashboard["summary"]["current_stage"]
            == "DISPATCHED"
        and queue["status"] == "DISPATCHED"
        and len(history["audits"]) >= 1,
        "PHASE2M_PERSISTENCE_RESTORE_PASS",
    )

    print("PHASE2M_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase2m_e2e.db"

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
            "PHASE2M_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE2M_PRODUCTION_WORKFLOW_E2E_PASS = True"
    )
    print(
        "PHASE2M_PHASE2_FINAL_GATE_PASS = True"
    )


if __name__ == "__main__":
    if (
        len(sys.argv) >= 3
        and sys.argv[1] == "--worker"
    ):
        run_worker(sys.argv[2])
    else:
        run_parent()
