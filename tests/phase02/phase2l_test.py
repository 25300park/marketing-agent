# -*- coding: utf-8 -*-
import subprocess
import sys
import tempfile
from pathlib import Path


NOW = "2026-08-15T01:00:00+00:00"
LATER = "2026-08-15T01:02:00+00:00"


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= True")


def seed_failed_queue(store):
    from phase2i_test import (
        prepare_approved_content,
        prepare_ready_asset,
    )
    from publisher_job_service import (
        PublisherJobService,
    )
    from publish_queue_service import (
        PublishQueueService,
    )

    content_id, approval, ceo = (
        prepare_approved_content(store)
    )
    asset = prepare_ready_asset(
        store,
        content_id,
    )
    workflow = store.get_content_workflow(
        content_id
    )

    publisher = PublisherJobService(store)
    job = publisher.create_job(
        approval["approval_id"],
        {
            "job_id": "PUB_PHASE2L_001",
            "channel": "INSTAGRAM",
            "target_ref": "MRHOMES_IG",
            "asset_ids": [asset["asset_id"]],
        },
    )
    job = publisher.mark_preview_ready(
        job["job_id"]
    )

    queue = PublishQueueService(store)
    item = queue.enqueue(
        job["job_id"],
        {
            "queue_id": "QUEUE_PHASE2L_001",
            "scheduled_for": NOW,
            "priority": 80,
            "max_attempts": 1,
        },
    )
    claim = queue.claim_next(
        worker_id="10",
        now=NOW,
        lease_seconds=60,
    )
    failed = queue.complete_claim(
        claim["queue_id"],
        claim["claim_token"],
        success=False,
        error="PHASE2L_SEEDED_FAILURE",
        retry_delay_seconds=60,
        now=NOW,
    )

    return {
        "content_id": content_id,
        "campaign_id": workflow["campaign_id"],
        "approval": approval,
        "ceo": ceo,
        "publisher": publisher,
        "job": job,
        "queue_service": queue,
        "queue": failed,
    }


def run_worker(db_path):
    from memory_store import MemoryStore
    from workflow_audit_recovery_service import (
        WorkflowAuditRecoveryService,
    )

    store = MemoryStore(db_path)
    seeded = seed_failed_queue(store)
    service = WorkflowAuditRecoveryService(store)

    require(
        seeded["queue"]["status"] == "FAILED",
        "PHASE2L_FAILURE_SEED_PASS",
    )

    scan = service.scan_campaign_integrity(
        seeded["campaign_id"]
    )
    require(
        scan["ok"] is False
        and scan["issue_count"] >= 1
        and any(
            item["entity_id"]
            == seeded["queue"]["queue_id"]
            for item in scan["issues"]
        ),
        "PHASE2L_INTEGRITY_SCAN_PASS",
    )

    audits = service.list_audits(
        campaign_id=seeded["campaign_id"]
    )
    require(
        len(audits) >= 1
        and audits[0]["event_type"]
            == "INTEGRITY_SCAN",
        "PHASE2L_AUDIT_EVENT_PASS",
    )

    recovered = service.recover_failed_queue(
        seeded["queue"]["queue_id"],
        actor="SYSTEM",
        next_attempt_at=NOW,
    )
    require(
        recovered["recovered"] is True
        and recovered["queue"]["status"]
            == "RETRY_WAIT"
        and recovered["queue"]["attempt_count"]
            == 0,
        "PHASE2L_FAILED_QUEUE_RECOVERY_PASS",
    )

    recoveries = service.list_recoveries(
        campaign_id=seeded["campaign_id"]
    )
    require(
        len(recoveries) >= 1
        and recoveries[0]["status"]
            == "COMPLETED",
        "PHASE2L_RECOVERY_HISTORY_PASS",
    )

    # Simulate abandoned claim and recover after lease expiration.
    claimed = seeded["queue_service"].claim_next(
        worker_id="10",
        now=NOW,
        lease_seconds=60,
    )
    require(
        claimed["status"] == "CLAIMED",
        "PHASE2L_EXPIRED_CLAIM_SEED_PASS",
    )

    expired = service.recover_expired_claims(
        now=LATER,
        actor="SYSTEM",
    )
    current = seeded["queue_service"].get(
        claimed["queue_id"]
    )
    require(
        expired["recovered_count"] == 1
        and current["status"] == "RETRY_WAIT"
        and current["claimed_by"] == "",
        "PHASE2L_EXPIRED_CLAIM_RECOVERY_PASS",
    )

    # Fail it again, revoke approval, then recovery must fail closed.
    claim2 = seeded["queue_service"].claim_next(
        worker_id="10",
        now=LATER,
        lease_seconds=60,
    )
    failed2 = seeded["queue_service"].complete_claim(
        claim2["queue_id"],
        claim2["claim_token"],
        success=False,
        error="PHASE2L_SECOND_FAILURE",
        retry_delay_seconds=60,
        now=LATER,
    )
    require(
        failed2["status"] == "FAILED",
        "PHASE2L_SECOND_FAILURE_PASS",
    )

    seeded["ceo"].revoke(
        seeded["approval"]["approval_id"],
        actor="CEO",
        note="Phase 2-L recovery gate test.",
    )

    blocked = service.recover_failed_queue(
        failed2["queue_id"],
        actor="SYSTEM",
        next_attempt_at=LATER,
    )
    require(
        blocked["recovered"] is False
        and blocked["reason"]
            == "PUBLISHER_JOB_REQUIRES_APPROVED_CEO"
        and blocked["action"]["status"]
            == "BLOCKED"
        and blocked["queue"]["status"]
            == "FAILED",
        "PHASE2L_AUTHORITY_REVALIDATION_FAIL_CLOSED_PASS",
    )

    history = service.build_operational_history(
        seeded["campaign_id"]
    )
    require(
        len(history["audits"]) >= 3
        and len(history["recoveries"]) >= 3,
        "PHASE2L_OPERATIONAL_HISTORY_PASS",
    )

    metrics = store.get_persistence_metrics()
    require(
        metrics["counts"]["workflow_audit_events"]
            >= 3
        and metrics["counts"]["recovery_actions"]
            >= 3,
        "PHASE2L_PERSISTENCE_METRICS_PASS",
    )

    # API coverage in Flask-capable environment.
    import api as api_module

    original_store = api_module.memory_store
    try:
        api_module.memory_store = store
        client = api_module.app.test_client()

        response = client.post(
            "/api/campaigns/"
            + seeded["campaign_id"]
            + "/integrity-scan"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is False
            and body["issue_count"] >= 1,
            "PHASE2L_AUDIT_API_SCAN_PASS",
        )

        response = client.get(
            "/api/workflow-audit"
            "?campaign_id="
            + seeded["campaign_id"]
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["count"] >= 1,
            "PHASE2L_AUDIT_API_LIST_PASS",
        )

        response = client.get(
            "/api/campaigns/"
            + seeded["campaign_id"]
            + "/operational-history"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and len(body["recoveries"]) >= 3,
            "PHASE2L_HISTORY_API_PASS",
        )

        response = client.post(
            "/api/publish-queue/"
            + failed2["queue_id"]
            + "/recover",
            json={
                "actor": "SYSTEM",
                "next_attempt_at": LATER,
            },
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["recovered"] is False
            and body["reason"]
                == "PUBLISHER_JOB_REQUIRES_APPROVED_CEO",
            "PHASE2L_RECOVERY_API_FAIL_CLOSED_PASS",
        )

    finally:
        api_module.memory_store = original_store

    print("PHASE2L_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase2l_test.db"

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
            "PHASE2L_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE2L_AUDIT_RECOVERY_PASS = True"
    )


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--worker":
        run_worker(sys.argv[2])
    else:
        run_parent()
