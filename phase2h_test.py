# -*- coding: utf-8 -*-
import subprocess
import sys
import tempfile
from pathlib import Path


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= True")


def seed_evidence_ready_content(store):
    from fact_binding_service import FactBindingService
    from phase2f_test import seed_review_ready_content, seed_provided_fact

    content_id = seed_review_ready_content(store)
    fact_id = seed_provided_fact(store)
    fact_service = FactBindingService(store)

    factual = fact_service.create_claim(
        content_id,
        {
            "claim_id": "CLAIM_PHASE2H_FACT",
            "claim_text": "Monthly rent is PHP 85,000.",
            "claim_type": "FACTUAL",
            "requires_evidence": True,
            "created_by_agent_id": "06",
        },
    )
    fact_service.bind_fact(factual["claim_id"], fact_id, 1)
    fact_service.mark_claim_ready(factual["claim_id"])

    cta = fact_service.create_claim(
        content_id,
        {
            "claim_id": "CLAIM_PHASE2H_CTA",
            "claim_text": "Contact MRHOMES for viewing.",
            "claim_type": "NON_FACTUAL",
            "requires_evidence": False,
        },
    )
    fact_service.mark_claim_ready(cta["claim_id"])

    evidence = fact_service.prepare_for_qa(content_id)
    if not evidence["ready_for_qa"]:
        raise AssertionError("Phase 2-H seed evidence not ready")

    return content_id, fact_service


def create_qa_decision(store, content_id, review_id, status, reason):
    from qa_production_service import QAProductionService

    service = QAProductionService(
        store,
        agent_executor=lambda prompt: {
            "status": status,
            "reason": reason,
            "findings": [],
        },
    )
    review = service.create_review(
        content_id,
        {
            "review_id": review_id,
            "reviewer_agent_id": "09",
        },
    )
    return service.run_review(review["review_id"])


def run_worker(db_path):
    from memory_store import MemoryStore
    from ceo_approval_service import CEOApprovalService

    store = MemoryStore(db_path)
    content_id, fact_service = seed_evidence_ready_content(store)
    ceo = CEOApprovalService(store)

    qa_pass = create_qa_decision(
        store,
        content_id,
        "QA_PHASE2H_PASS",
        "PASS",
        "All factual claims have valid evidence.",
    )

    require(
        qa_pass["status"] == "PASS"
        and qa_pass["reviewer_agent_id"] == "09",
        "PHASE2H_QA_PASS_GATE_PASS",
    )

    approval = ceo.create_approval(
        qa_pass["review_id"],
        {
            "approval_id": "CEO_PHASE2H_APPROVE",
            "actor": "CEO",
            "note": "Ready for CEO decision.",
        },
    )

    require(
        approval["status"] == "PENDING"
        and approval["content_id"] == content_id
        and approval["review_id"] == qa_pass["review_id"]
        and len(approval["content_hash"]) == 64
        and len(approval["evidence_hash"]) == 64
        and len(approval["qa_decision_hash"]) == 64,
        "PHASE2H_APPROVAL_REQUEST_CREATE_PASS",
    )

    repeated = ceo.create_approval(
        qa_pass["review_id"],
        {
            "approval_id": "CEO_PHASE2H_OTHER_ID",
            "actor": "CEO",
        },
    )
    require(
        repeated["idempotent"] is True
        and repeated["approval_id"] == "CEO_PHASE2H_APPROVE",
        "PHASE2H_APPROVAL_IDEMPOTENCY_PASS",
    )

    approved = ceo.decide(
        approval["approval_id"],
        approved=True,
        note="CEO approved.",
        actor="CEO",
    )
    require(
        approved["status"] == "APPROVED"
        and approved["approved_for_publish"] is True
        and approved["decided_at"],
        "PHASE2H_CEO_APPROVE_PASS",
    )

    authorization = ceo.get_publish_authorization(content_id)
    require(
        authorization["authorized"] is True
        and authorization["reason"] == "APPROVED_FOR_PUBLISH"
        and authorization["approval"]["approval_id"]
        == approved["approval_id"],
        "PHASE2H_PUBLISH_AUTHORIZATION_PASS",
    )

    immutable = False
    try:
        ceo.decide(
            approval["approval_id"],
            approved=False,
            actor="CEO",
        )
    except ValueError as exc:
        immutable = str(exc) == "CEO_APPROVAL_ALREADY_DECIDED"
    require(
        immutable,
        "PHASE2H_DECISION_IMMUTABILITY_PASS",
    )

    revoked = ceo.revoke(
        approved["approval_id"],
        note="CEO revoked approval.",
        actor="CEO",
    )
    require(
        revoked["status"] == "REVOKED"
        and revoked["approved_for_publish"] is False
        and revoked["revoked_at"],
        "PHASE2H_CEO_REVOKE_PASS",
    )

    authorization = ceo.get_publish_authorization(content_id)
    require(
        authorization["authorized"] is False
        and authorization["reason"] == "CEO_APPROVAL_REQUIRED",
        "PHASE2H_REVOKE_INVALIDATES_PUBLISH_PASS",
    )

    qa_reject_path = create_qa_decision(
        store,
        content_id,
        "QA_PHASE2H_REJECT_PATH",
        "PASS",
        "Evidence valid; awaiting CEO.",
    )
    reject_request = ceo.create_approval(
        qa_reject_path["review_id"],
        {"approval_id": "CEO_PHASE2H_REJECT"},
    )
    rejected = ceo.decide(
        reject_request["approval_id"],
        approved=False,
        note="CEO rejected.",
        actor="CEO",
    )
    require(
        rejected["status"] == "REJECTED"
        and rejected["approved_for_publish"] is False,
        "PHASE2H_CEO_REJECT_PASS",
    )

    nonpass = create_qa_decision(
        store,
        content_id,
        "QA_PHASE2H_NONPASS",
        "REVISE",
        "Copy requires revision.",
    )
    qa_gate = False
    try:
        ceo.create_approval(
            nonpass["review_id"],
            {"approval_id": "CEO_PHASE2H_NONPASS"},
        )
    except ValueError as exc:
        qa_gate = str(exc) == "CEO_APPROVAL_REQUIRES_QA_PASS"
    require(
        qa_gate,
        "PHASE2H_NONPASS_QA_BLOCK_PASS",
    )

    qa_actor = create_qa_decision(
        store,
        content_id,
        "QA_PHASE2H_ACTOR",
        "PASS",
        "Evidence valid.",
    )
    actor_block = False
    try:
        ceo.create_approval(
            qa_actor["review_id"],
            {
                "approval_id": "CEO_PHASE2H_BAD_ACTOR",
                "actor": "Agent 06",
            },
        )
    except ValueError as exc:
        actor_block = str(exc) == "CEO_APPROVAL_ACTOR_REQUIRED"
    require(
        actor_block,
        "PHASE2H_CEO_AUTHORITY_GATE_PASS",
    )

    qa_drift = create_qa_decision(
        store,
        content_id,
        "QA_PHASE2H_DRIFT",
        "PASS",
        "Evidence valid at QA time.",
    )
    drift_request = ceo.create_approval(
        qa_drift["review_id"],
        {"approval_id": "CEO_PHASE2H_DRIFT"},
    )

    late_claim = fact_service.create_claim(
        content_id,
        {
            "claim_id": "CLAIM_PHASE2H_LATE",
            "claim_text": "Schedule a viewing today.",
            "claim_type": "NON_FACTUAL",
            "requires_evidence": False,
        },
    )
    fact_service.mark_claim_ready(late_claim["claim_id"])

    drift_blocked = False
    try:
        ceo.decide(
            drift_request["approval_id"],
            approved=True,
            actor="CEO",
        )
    except ValueError as exc:
        drift_blocked = str(exc) == "CEO_EVIDENCE_CHANGED"

    require(
        drift_blocked
        and ceo.get_approval(drift_request["approval_id"])["status"]
        == "PENDING",
        "PHASE2H_EVIDENCE_DRIFT_FAIL_CLOSED_PASS",
    )

    qa_api = create_qa_decision(
        store,
        content_id,
        "QA_PHASE2H_API",
        "PASS",
        "Updated evidence valid.",
    )

    import api as api_module

    original_store = api_module.memory_store
    try:
        api_module.memory_store = store
        client = api_module.app.test_client()

        response = client.post(
            "/api/qa-reviews/"
            + qa_api["review_id"]
            + "/ceo-approvals",
            json={
                "approval_id": "CEO_PHASE2H_API",
                "actor": "CEO",
            },
        )
        body = response.get_json()
        require(
            response.status_code == 201
            and body["ok"] is True
            and body["approval"]["status"] == "PENDING",
            "PHASE2H_CEO_API_CREATE_PASS",
        )

        response = client.post(
            "/api/ceo-approvals/CEO_PHASE2H_API/approve",
            json={
                "actor": "CEO",
                "note": "API approval.",
            },
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["approval"]["status"] == "APPROVED",
            "PHASE2H_CEO_API_APPROVE_PASS",
        )

        response = client.get(
            f"/api/content-workflows/{content_id}"
            "/publish-authorization"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["authorized"] is True
            and body["reason"] == "APPROVED_FOR_PUBLISH",
            "PHASE2H_PUBLISH_AUTH_API_PASS",
        )

        response = client.get(
            f"/api/content-workflows/{content_id}/ceo-approvals"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["count"] >= 4,
            "PHASE2H_CEO_API_LIST_PASS",
        )

    finally:
        api_module.memory_store = original_store

    metrics = store.get_persistence_metrics()
    require(
        metrics["counts"]["ceo_approvals"] >= 4,
        "PHASE2H_PERSISTENCE_METRICS_PASS",
    )

    print("PHASE2H_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase2h_test.db"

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
            "PHASE2H_WINDOWS_DB_CLEANUP_PASS",
        )

    print("PHASE2H_CEO_APPROVAL_WORKFLOW_PASS = True")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--worker":
        run_worker(sys.argv[2])
    else:
        run_parent()
