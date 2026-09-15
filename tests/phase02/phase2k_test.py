# -*- coding: utf-8 -*-
import subprocess
import sys
import tempfile
from pathlib import Path


NOW = "2026-08-15T01:00:00+00:00"


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= True")


def seed_campaign_pipeline(store):
    from phase2i_test import (
        prepare_approved_content,
        prepare_ready_asset,
    )
    from publisher_job_service import PublisherJobService
    from publish_queue_service import PublishQueueService

    content_id, approval, _ = prepare_approved_content(store)
    asset = prepare_ready_asset(store, content_id)

    workflow = store.get_content_workflow(content_id)
    campaign_id = workflow["campaign_id"]

    publisher = PublisherJobService(store)
    job = publisher.create_job(
        approval["approval_id"],
        {
            "job_id": "PUB_PHASE2K_001",
            "channel": "INSTAGRAM",
            "target_ref": "MRHOMES_IG",
            "asset_ids": [asset["asset_id"]],
        },
    )
    job = publisher.mark_preview_ready(job["job_id"])

    queue_service = PublishQueueService(store)
    queue = queue_service.enqueue(
        job["job_id"],
        {
            "queue_id": "QUEUE_PHASE2K_001",
            "scheduled_for": NOW,
            "priority": 80,
            "max_attempts": 1,
        },
    )

    return {
        "campaign_id": campaign_id,
        "content_id": content_id,
        "approval": approval,
        "asset": asset,
        "job": job,
        "queue": queue,
        "queue_service": queue_service,
    }


def run_worker(db_path):
    from memory_store import MemoryStore
    from campaign_dashboard_service import (
        CampaignDashboardService,
    )

    store = MemoryStore(db_path)
    seeded = seed_campaign_pipeline(store)

    service = CampaignDashboardService(store)
    snapshot = service.build_campaign_snapshot(
        seeded["campaign_id"]
    )

    require(
        snapshot["campaign"]["campaign_id"]
            == seeded["campaign_id"]
        and snapshot["counts"]["briefs"] >= 1
        and snapshot["counts"]["contents"] >= 1,
        "PHASE2K_CAMPAIGN_SNAPSHOT_PASS",
    )

    require(
        snapshot["counts"]["creative_briefs"] >= 1
        and snapshot["counts"]["assets"] >= 1
        and snapshot["counts"]["claims"] >= 1
        and snapshot["counts"]["qa_reviews"] >= 1
        and snapshot["counts"]["ceo_approvals"] >= 1
        and snapshot["counts"]["publisher_jobs"] >= 1
        and snapshot["counts"]["queue_items"] >= 1,
        "PHASE2K_FULL_PIPELINE_COUNTS_PASS",
    )

    require(
        snapshot["summary"]["current_stage"] == "QUEUE"
        and snapshot["status_counts"]["ceo"].get(
            "APPROVED",
            0,
        ) >= 1
        and snapshot["status_counts"]["publisher"].get(
            "PREVIEW_READY",
            0,
        ) >= 1
        and snapshot["status_counts"]["queue"].get(
            "SCHEDULED",
            0,
        ) >= 1,
        "PHASE2K_STAGE_STATUS_PASS",
    )

    overview = service.build_overview()
    require(
        overview["campaign_count"] >= 1
        and any(
            item["campaign"]["campaign_id"]
                == seeded["campaign_id"]
            for item in overview["campaigns"]
        ),
        "PHASE2K_OVERVIEW_PASS",
    )

    # Turn queue terminal-failed to verify attention visibility.
    claimed = seeded["queue_service"].claim_next(
        worker_id="10",
        now=NOW,
        lease_seconds=60,
    )
    failed = seeded["queue_service"].complete_claim(
        claimed["queue_id"],
        claimed["claim_token"],
        success=False,
        error="PHASE2K_TEST_FAILURE",
        retry_delay_seconds=60,
        now=NOW,
    )
    require(
        failed["status"] == "FAILED",
        "PHASE2K_FAILURE_SEED_PASS",
    )

    attention = service.build_campaign_snapshot(
        seeded["campaign_id"]
    )
    require(
        attention["summary"]["health"] == "BLOCKED"
        and attention["summary"]["queue_failed"] == 1
        and attention["summary"]["blocked_count"] >= 1,
        "PHASE2K_ATTENTION_VISIBILITY_PASS",
    )

    overview = service.build_overview()
    require(
        overview["attention_count"] >= 1
        and overview["queue_failed"] >= 1,
        "PHASE2K_AGGREGATE_KPI_PASS",
    )

    missing_blocked = False
    try:
        service.build_campaign_snapshot(
            "CAMPAIGN_DOES_NOT_EXIST"
        )
    except ValueError as exc:
        missing_blocked = (
            str(exc) == "CAMPAIGN_NOT_FOUND"
        )
    require(
        missing_blocked,
        "PHASE2K_UNKNOWN_CAMPAIGN_FAIL_CLOSED_PASS",
    )

    # UI anchors can be validated without a browser.
    workspace = (
        Path(__file__).with_name("workspace.html")
        .read_text(encoding="utf-8")
    )
    require(
        "Campaign Operations Dashboard" in workspace
        and "openCampaignDashboard()" in workspace
        and "/api/campaign-dashboard" in workspace,
        "PHASE2K_DASHBOARD_UI_ANCHOR_PASS",
    )

    # API coverage in the user's Flask-capable environment.
    import api as api_module

    original_store = api_module.memory_store
    try:
        api_module.memory_store = store
        client = api_module.app.test_client()

        response = client.get(
            "/api/campaign-dashboard"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["campaign_count"] >= 1
            and body["queue_failed"] >= 1,
            "PHASE2K_DASHBOARD_API_OVERVIEW_PASS",
        )

        response = client.get(
            "/api/campaign-dashboard/"
            + seeded["campaign_id"]
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["summary"]["health"] == "BLOCKED"
            and body["counts"]["publisher_jobs"] >= 1,
            "PHASE2K_DASHBOARD_API_DETAIL_PASS",
        )

        response = client.get(
            "/api/campaign-dashboard/CAMPAIGN_DOES_NOT_EXIST"
        )
        body = response.get_json()
        require(
            response.status_code == 404
            and body["ok"] is False
            and body["error"] == "CAMPAIGN_NOT_FOUND",
            "PHASE2K_DASHBOARD_API_FAIL_CLOSED_PASS",
        )

    finally:
        api_module.memory_store = original_store

    print("PHASE2K_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase2k_test.db"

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
            "PHASE2K_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE2K_CAMPAIGN_DASHBOARD_PASS = True"
    )


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--worker":
        run_worker(sys.argv[2])
    else:
        run_parent()
