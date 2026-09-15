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
    from fact_binding_service import FactBindingService
    from qa_production_service import QAProductionService
    from phase2f_test import (
        seed_review_ready_content,
        seed_provided_fact,
    )

    store = MemoryStore(db_path)
    fact_service = FactBindingService(store)

    content_id = seed_review_ready_content(store)
    fact_id = seed_provided_fact(store)

    factual = fact_service.create_claim(
        content_id,
        {
            "claim_id": "CLAIM_PHASE2G_RENT",
            "claim_text": "Monthly rent is PHP 85,000.",
            "claim_type": "FACTUAL",
            "requires_evidence": True,
            "created_by_agent_id": "06",
        },
    )
    fact_service.bind_fact(
        factual["claim_id"],
        fact_id,
        1,
    )
    fact_service.mark_claim_ready(
        factual["claim_id"]
    )

    cta = fact_service.create_claim(
        content_id,
        {
            "claim_id": "CLAIM_PHASE2G_CTA",
            "claim_text": "Contact MRHOMES for viewing.",
            "claim_type": "NON_FACTUAL",
            "requires_evidence": False,
        },
    )
    fact_service.mark_claim_ready(
        cta["claim_id"]
    )

    evidence = fact_service.prepare_for_qa(
        content_id
    )
    require(
        evidence["ready_for_qa"] is True
        and evidence["coverage_ratio"] == 1.0,
        "PHASE2G_EVIDENCE_GATE_PASS",
    )

    pass_service = QAProductionService(
        store,
        agent_executor=lambda prompt: {
            "status": "PASS",
            "reason": "All factual claims have valid evidence.",
            "findings": [],
        },
    )

    review = pass_service.create_review(
        content_id,
        {
            "review_id": "QA_PHASE2G_PASS",
            "reviewer_agent_id": "09",
        },
    )
    require(
        review["status"] == "PENDING"
        and review["content_version"] == 1
        and len(review["content_hash"]) == 64
        and len(review["evidence_hash"]) == 64,
        "PHASE2G_QA_REVIEW_CREATE_PASS",
    )

    repeated = pass_service.create_review(
        content_id,
        {
            "review_id": "QA_PHASE2G_PASS",
            "reviewer_agent_id": "09",
        },
    )
    require(
        repeated["idempotent"] is True,
        "PHASE2G_REVIEW_IDEMPOTENCY_PASS",
    )

    decided = pass_service.run_review(
        review["review_id"]
    )
    require(
        decided["status"] == "PASS"
        and decided["reviewer_agent_id"] == "09"
        and decided["decided_at"],
        "PHASE2G_QA_PASS_DECISION_PASS",
    )

    duplicate_decision_blocked = False
    try:
        pass_service.run_review(
            review["review_id"]
        )
    except ValueError as exc:
        duplicate_decision_blocked = (
            str(exc) == "QA_REVIEW_ALREADY_DECIDED"
        )
    require(
        duplicate_decision_blocked,
        "PHASE2G_DECISION_IMMUTABILITY_PASS",
    )

    revise_service = QAProductionService(
        store,
        agent_executor=lambda prompt: {
            "status": "REVISE",
            "reason": "CTA wording needs revision.",
            "findings": [
                {
                    "code": "CTA_CLARITY",
                    "message": "Clarify the CTA.",
                }
            ],
        },
    )
    revise = revise_service.create_review(
        content_id,
        {
            "review_id": "QA_PHASE2G_REVISE",
        },
    )
    revise = revise_service.run_review(
        revise["review_id"]
    )
    revision_requests = (
        revise_service.list_revision_requests(
            content_id,
            "OPEN",
        )
    )
    require(
        revise["status"] == "REVISE"
        and len(revision_requests) == 1
        and revision_requests[0]["review_id"]
            == "QA_PHASE2G_REVISE",
        "PHASE2G_REVISION_REQUEST_PASS",
    )

    block_service = QAProductionService(
        store,
        agent_executor=lambda prompt: {
            "status": "BLOCK",
            "reason": "Policy conflict.",
            "findings": [{"code": "POLICY"}],
        },
    )
    blocked = block_service.create_review(
        content_id,
        {
            "review_id": "QA_PHASE2G_BLOCK",
        },
    )
    blocked = block_service.run_review(
        blocked["review_id"]
    )
    require(
        blocked["status"] == "BLOCK"
        and len(
            block_service.list_revision_requests(
                content_id
            )
        ) == 1,
        "PHASE2G_QA_BLOCK_DECISION_PASS",
    )

    unauthorized = False
    try:
        pass_service.create_review(
            content_id,
            {
                "review_id": "QA_PHASE2G_BAD_ACTOR",
                "reviewer_agent_id": "06",
            },
        )
    except ValueError as exc:
        unauthorized = (
            str(exc)
            == "QA_REVIEWER_AGENT_09_REQUIRED"
        )
    require(
        unauthorized,
        "PHASE2G_AGENT09_AUTHORITY_GATE_PASS",
    )

    invalid_response_service = QAProductionService(
        store,
        agent_executor=lambda prompt: "not-json",
    )
    invalid = invalid_response_service.create_review(
        content_id,
        {"review_id": "QA_PHASE2G_BAD_RESPONSE"},
    )
    invalid_response_blocked = False
    try:
        invalid_response_service.run_review(
            invalid["review_id"]
        )
    except ValueError as exc:
        invalid_response_blocked = (
            str(exc) == "QA_AGENT_INVALID_JSON"
        )
    require(
        invalid_response_blocked
        and invalid_response_service.get_review(
            invalid["review_id"]
        )["status"] == "PENDING",
        "PHASE2G_AGENT_RESPONSE_FAIL_CLOSED_PASS",
    )

    # API surface uses injected fake Agent 09 executor; no Gemini call.
    import api as api_module

    original_store = api_module.memory_store
    original_executor = api_module._qa_agent_executor

    try:
        api_module.memory_store = store
        api_module._qa_agent_executor = lambda prompt: {
            "status": "PASS",
            "reason": "API QA evidence valid.",
            "findings": [],
        }
        client = api_module.app.test_client()

        response = client.post(
            f"/api/content-workflows/{content_id}/qa-reviews",
            json={
                "review_id": "QA_PHASE2G_API",
                "reviewer_agent_id": "09",
            },
        )
        body = response.get_json()
        require(
            response.status_code == 201
            and body["ok"] is True
            and body["review"]["status"] == "PENDING",
            "PHASE2G_QA_API_CREATE_PASS",
        )

        response = client.post(
            "/api/qa-reviews/QA_PHASE2G_API/run"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["review"]["status"] == "PASS",
            "PHASE2G_QA_API_RUN_PASS",
        )

        response = client.get(
            f"/api/content-workflows/{content_id}/qa-reviews"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["count"] >= 5,
            "PHASE2G_QA_API_LIST_PASS",
        )

        response = client.get(
            f"/api/content-workflows/{content_id}/revision-requests?status=OPEN"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["count"] == 1,
            "PHASE2G_REVISION_API_LIST_PASS",
        )

    finally:
        api_module.memory_store = original_store
        api_module._qa_agent_executor = original_executor

    # Create a pending review, then change the evidence set.
    drift = pass_service.create_review(
        content_id,
        {"review_id": "QA_PHASE2G_DRIFT"},
    )

    late_claim = fact_service.create_claim(
        content_id,
        {
            "claim_id": "CLAIM_PHASE2G_LATE",
            "claim_text": "Schedule a viewing today.",
            "claim_type": "NON_FACTUAL",
            "requires_evidence": False,
        },
    )
    fact_service.mark_claim_ready(
        late_claim["claim_id"]
    )

    evidence_drift_blocked = False
    try:
        pass_service.run_review(
            drift["review_id"]
        )
    except ValueError as exc:
        evidence_drift_blocked = (
            str(exc) == "QA_EVIDENCE_CHANGED"
        )

    require(
        evidence_drift_blocked
        and pass_service.get_review(
            drift["review_id"]
        )["status"] == "PENDING",
        "PHASE2G_EVIDENCE_SNAPSHOT_LOCK_PASS",
    )

    metrics = store.get_persistence_metrics()
    require(
        metrics["counts"]["qa_reviews"] >= 6
        and metrics["counts"]["revision_requests"] == 1,
        "PHASE2G_PERSISTENCE_METRICS_PASS",
    )

    print("PHASE2G_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase2g_test.db"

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
            print(result.stderr, end="", file=sys.stderr)

        require(
            result.returncode == 0,
            "PHASE2G_WINDOWS_DB_CLEANUP_PASS",
        )

    print("PHASE2G_QA_PRODUCTION_WORKFLOW_PASS = True")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--worker":
        run_worker(sys.argv[2])
    else:
        run_parent()
