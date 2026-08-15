# -*- coding: utf-8 -*-
import subprocess
import sys
import tempfile
from pathlib import Path


BASE_NOW = "2026-08-15T01:00:00+00:00"
FUTURE = "2026-08-15T02:00:00+00:00"


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= True")


def prepare_preview_job(store):
    from phase2i_test import (
        prepare_approved_content,
        prepare_ready_asset,
    )
    from publisher_job_service import (
        PublisherJobService,
    )

    content_id, approval, ceo = (
        prepare_approved_content(store)
    )
    asset = prepare_ready_asset(
        store,
        content_id,
    )

    publisher = PublisherJobService(store)
    job = publisher.create_job(
        approval["approval_id"],
        {
            "job_id": "PUB_PHASE2J_001",
            "channel": "INSTAGRAM",
            "target_ref": "MRHOMES_IG",
            "asset_ids": [asset["asset_id"]],
        },
    )
    job = publisher.mark_preview_ready(
        job["job_id"]
    )

    return content_id, approval, ceo, publisher, job


def create_second_preview_job(
    store,
    approval,
    publisher,
):
    job = publisher.create_job(
        approval["approval_id"],
        {
            "job_id": "PUB_PHASE2J_002",
            "channel": "FACEBOOK",
            "target_ref": "MRHOMES_FB",
        },
    )
    return publisher.mark_preview_ready(
        job["job_id"]
    )


def run_worker(db_path):
    from memory_store import MemoryStore
    from publish_queue_service import (
        PublishQueueService,
    )

    store = MemoryStore(db_path)
    (
        content_id,
        approval1,
        ceo,
        publisher,
        job1,
    ) = prepare_preview_job(store)

    job2 = create_second_preview_job(
        store,
        approval1,
        publisher,
    )

    queue = PublishQueueService(store)

    item1 = queue.enqueue(
        job1["job_id"],
        {
            "queue_id": "QUEUE_PHASE2J_001",
            "scheduled_for": BASE_NOW,
            "priority": 50,
            "max_attempts": 3,
        },
    )
    require(
        item1["status"] == "SCHEDULED"
        and item1["attempt_count"] == 0
        and item1["max_attempts"] == 3,
        "PHASE2J_QUEUE_ENQUEUE_PASS",
    )

    repeated = queue.enqueue(
        job1["job_id"],
        {
            "queue_id": "QUEUE_OTHER",
            "scheduled_for": BASE_NOW,
            "priority": 50,
            "max_attempts": 3,
        },
    )
    require(
        repeated["idempotent"] is True
        and repeated["queue_id"]
            == "QUEUE_PHASE2J_001",
        "PHASE2J_QUEUE_IDEMPOTENCY_PASS",
    )

    item2 = queue.enqueue(
        job2["job_id"],
        {
            "queue_id": "QUEUE_PHASE2J_002",
            "scheduled_for": BASE_NOW,
            "priority": 90,
            "max_attempts": 2,
        },
    )

    due = queue.list_due(
        now=BASE_NOW
    )
    require(
        len(due) == 2
        and due[0]["queue_id"]
            == item2["queue_id"]
        and due[1]["queue_id"]
            == item1["queue_id"],
        "PHASE2J_DUE_PRIORITY_ORDER_PASS",
    )

    claimed = queue.claim_next(
        worker_id="10",
        now=BASE_NOW,
        lease_seconds=300,
    )
    require(
        claimed["queue_id"] == item2["queue_id"]
        and claimed["status"] == "CLAIMED"
        and claimed["claimed_by"] == "10"
        and claimed["attempt_count"] == 1
        and bool(claimed["claim_token"]),
        "PHASE2J_ATOMIC_CLAIM_PASS",
    )

    invalid_token = False
    try:
        queue.complete_claim(
            claimed["queue_id"],
            "WRONG_TOKEN",
            success=True,
            now=BASE_NOW,
        )
    except ValueError as exc:
        invalid_token = (
            str(exc)
            == "PUBLISH_QUEUE_CLAIM_TOKEN_INVALID"
        )
    require(
        invalid_token,
        "PHASE2J_CLAIM_TOKEN_FAIL_CLOSED_PASS",
    )

    retry = queue.complete_claim(
        claimed["queue_id"],
        claimed["claim_token"],
        success=False,
        error="TRANSIENT_CHANNEL_ERROR",
        retry_delay_seconds=60,
        now=BASE_NOW,
    )
    require(
        retry["status"] == "RETRY_WAIT"
        and retry["attempt_count"] == 1
        and retry["last_error"]
            == "TRANSIENT_CHANNEL_ERROR",
        "PHASE2J_RETRY_WAIT_PASS",
    )

    # Item 1 remains due while item 2 waits for retry.
    claimed1 = queue.claim_next(
        worker_id="Agent 10",
        now=BASE_NOW,
        lease_seconds=300,
    )
    require(
        claimed1["queue_id"]
            == item1["queue_id"]
        and claimed1["status"] == "CLAIMED",
        "PHASE2J_NEXT_DUE_CLAIM_PASS",
    )

    dispatched1 = queue.complete_claim(
        claimed1["queue_id"],
        claimed1["claim_token"],
        success=True,
        now=BASE_NOW,
    )
    require(
        dispatched1["status"] == "DISPATCHED"
        and dispatched1["dispatched_at"],
        "PHASE2J_DISPATCH_HANDOFF_PASS",
    )

    # Retry item becomes due after 60 seconds.
    claimed2 = queue.claim_next(
        worker_id="10",
        now="2026-08-15T01:01:01+00:00",
        lease_seconds=300,
    )
    require(
        claimed2["queue_id"]
            == item2["queue_id"]
        and claimed2["attempt_count"] == 2,
        "PHASE2J_RETRY_CLAIM_PASS",
    )

    terminal = queue.complete_claim(
        claimed2["queue_id"],
        claimed2["claim_token"],
        success=False,
        error="SECOND_FAILURE",
        retry_delay_seconds=60,
        now="2026-08-15T01:01:01+00:00",
    )
    require(
        terminal["status"] == "FAILED"
        and terminal["attempt_count"] == 2,
        "PHASE2J_MAX_RETRY_FAIL_CLOSED_PASS",
    )

    unauthorized = False
    try:
        queue.claim_next(
            worker_id="06",
            now=BASE_NOW,
        )
    except ValueError as exc:
        unauthorized = (
            str(exc)
            == "PUBLISH_QUEUE_AGENT10_REQUIRED"
        )
    require(
        unauthorized,
        "PHASE2J_AGENT10_AUTHORITY_GATE_PASS",
    )

    # Future schedule is not due.
    from phase2h_test import create_qa_decision
    qa3 = create_qa_decision(
        store,
        content_id,
        "QA_PHASE2J_003",
        "PASS",
        "Future queue evidence valid.",
    )
    req3 = ceo.create_approval(
        qa3["review_id"],
        {"approval_id": "CEO_PHASE2J_003"},
    )
    approval3 = ceo.decide(
        req3["approval_id"],
        approved=True,
        actor="CEO",
    )
    job3 = publisher.create_job(
        approval3["approval_id"],
        {
            "job_id": "PUB_PHASE2J_003",
            "channel": "TELEGRAM",
            "target_ref": "MRHOMES_TG",
        },
    )
    job3 = publisher.mark_preview_ready(
        job3["job_id"]
    )
    item3 = queue.enqueue(
        job3["job_id"],
        {
            "queue_id": "QUEUE_PHASE2J_003",
            "scheduled_for": FUTURE,
            "priority": 100,
        },
    )
    due_now = queue.list_due(
        now=BASE_NOW
    )
    require(
        all(
            item["queue_id"]
            != item3["queue_id"]
            for item in due_now
        ),
        "PHASE2J_FUTURE_SCHEDULE_GATE_PASS",
    )

    cancelled = queue.cancel(
        item3["queue_id"],
        "Campaign paused.",
    )
    require(
        cancelled["status"] == "CANCELLED"
        and cancelled["metadata"][
            "cancel_reason"
        ] == "Campaign paused.",
        "PHASE2J_QUEUE_CANCEL_PASS",
    )

    # PREVIEW_READY gate: a merely READY publisher job cannot be queued.
    qa4 = create_qa_decision(
        store,
        content_id,
        "QA_PHASE2J_004",
        "PASS",
        "Preview gate evidence valid.",
    )
    req4 = ceo.create_approval(
        qa4["review_id"],
        {"approval_id": "CEO_PHASE2J_004"},
    )
    approval4 = ceo.decide(
        req4["approval_id"],
        approved=True,
        actor="CEO",
    )
    job4 = publisher.create_job(
        approval4["approval_id"],
        {
            "job_id": "PUB_PHASE2J_004",
            "channel": "GENERIC",
            "target_ref": "INTERNAL",
        },
    )

    preview_gate = False
    try:
        queue.enqueue(
            job4["job_id"],
            {
                "queue_id": "QUEUE_PHASE2J_004",
                "scheduled_for": BASE_NOW,
            },
        )
    except ValueError as exc:
        preview_gate = (
            str(exc)
            == "PUBLISH_QUEUE_REQUIRES_PREVIEW_READY"
        )
    require(
        preview_gate,
        "PHASE2J_PREVIEW_READY_GATE_PASS",
    )

    # API coverage: create another preview-ready job.
    qa5 = create_qa_decision(
        store,
        content_id,
        "QA_PHASE2J_API",
        "PASS",
        "API queue evidence valid.",
    )
    req5 = ceo.create_approval(
        qa5["review_id"],
        {"approval_id": "CEO_PHASE2J_API"},
    )
    approval5 = ceo.decide(
        req5["approval_id"],
        approved=True,
        actor="CEO",
    )
    job5 = publisher.create_job(
        approval5["approval_id"],
        {
            "job_id": "PUB_PHASE2J_API",
            "channel": "WORDPRESS",
            "target_ref": "MRHOMES_WP",
        },
    )
    job5 = publisher.mark_preview_ready(
        job5["job_id"]
    )

    import api as api_module

    original_store = api_module.memory_store
    try:
        api_module.memory_store = store
        client = api_module.app.test_client()

        response = client.post(
            "/api/publisher-jobs/"
            + job5["job_id"]
            + "/queue",
            json={
                "queue_id": "QUEUE_PHASE2J_API",
                "scheduled_for": BASE_NOW,
                "priority": 70,
                "max_attempts": 3,
            },
        )
        body = response.get_json()
        require(
            response.status_code == 201
            and body["ok"] is True
            and body["queue"]["status"]
                == "SCHEDULED",
            "PHASE2J_QUEUE_API_ENQUEUE_PASS",
        )

        response = client.get(
            "/api/publish-queue/due"
            "?now=2026-08-15T01:00:00%2B00:00"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and any(
                item["queue_id"]
                == "QUEUE_PHASE2J_API"
                for item in body["queue"]
            ),
            "PHASE2J_QUEUE_API_DUE_PASS",
        )

        response = client.post(
            "/api/publish-queue/claim-next",
            json={
                "worker_id": "10",
                "now": BASE_NOW,
                "lease_seconds": 300,
            },
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["queue"]["queue_id"]
                == "QUEUE_PHASE2J_API"
            and body["queue"]["status"]
                == "CLAIMED",
            "PHASE2J_QUEUE_API_CLAIM_PASS",
        )
        api_claim = body["queue"]

        response = client.post(
            "/api/publish-queue/"
            "QUEUE_PHASE2J_API/complete",
            json={
                "claim_token":
                    api_claim["claim_token"],
                "success": True,
                "now": BASE_NOW,
            },
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["queue"]["status"]
                == "DISPATCHED",
            "PHASE2J_QUEUE_API_COMPLETE_PASS",
        )

    finally:
        api_module.memory_store = original_store

    metrics = store.get_persistence_metrics()
    require(
        metrics["counts"]["publish_queue"] >= 4,
        "PHASE2J_PERSISTENCE_METRICS_PASS",
    )

    print("PHASE2J_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase2j_test.db"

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
            "PHASE2J_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE2J_SCHEDULING_QUEUE_PASS = True"
    )


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--worker":
        run_worker(sys.argv[2])
    else:
        run_parent()
