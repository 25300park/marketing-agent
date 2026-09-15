# -*- coding: utf-8 -*-
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= True")


def seed_review_ready_content(store):
    campaign = store.create_campaign({
        "campaign_id": "CAMPAIGN_PHASE2F_TEST",
        "title": "Fact Binding Campaign",
        "objective": "Validate claim-level provenance",
        "status": "DRAFT",
        "priority": "HIGH",
        "owner_agent_id": "01",
        "created_by": "TEST",
    })

    source_task = store.create_campaign_task({
        "task_id": "TASK_PHASE2F_BRIEF",
        "campaign_id": campaign["campaign_id"],
        "title": "Campaign Brief Source",
        "assigned_agent_id": "01",
        "status": "DONE",
    })

    brief = store.create_campaign_brief({
        "brief_id": "BRIEF_PHASE2F_TEST",
        "campaign_id": campaign["campaign_id"],
        "title": "Fact Binding Brief",
        "objective": "Promote verified listing facts",
        "target_audience": {"segment": "renters"},
        "key_message": "Use evidence-backed facts only",
        "channels": ["INSTAGRAM"],
        "call_to_action": "View listing",
        "constraints": {"invent_facts": False},
        "success_metrics": {"qa_ready": True},
        "source_task_id": source_task["task_id"],
    })

    from campaign_brief_service import (
        CampaignBriefService,
    )

    brief = CampaignBriefService(
        store
    ).mark_ready(
        brief["brief_id"]
    )

    planner = store.create_campaign_task({
        "task_id": "TASK_PHASE2F_PLAN",
        "campaign_id": campaign["campaign_id"],
        "title": "Planner",
        "assigned_agent_id": "05",
        "status": "DONE",
    })

    copy_task = store.create_campaign_task({
        "task_id": "TASK_PHASE2F_COPY",
        "campaign_id": campaign["campaign_id"],
        "title": "Copy",
        "assigned_agent_id": "06",
        "status": "DONE",
        "depends_on": [
            planner["task_id"]
        ],
    })

    designer = store.create_campaign_task({
        "task_id": "TASK_PHASE2F_DESIGN",
        "campaign_id": campaign["campaign_id"],
        "title": "Designer",
        "assigned_agent_id": "07",
        "status": "DONE",
        "depends_on": [
            copy_task["task_id"]
        ],
    })

    content_id = "CONTENT_PHASE2F_TEST"

    store.create_content_workflow({
        "content_id": content_id,
        "campaign_id": campaign["campaign_id"],
        "brief_id": brief["brief_id"],
        "title": "Evidence-backed Listing Post",
        "channel": "INSTAGRAM",
        "planner_task_id": planner["task_id"],
        "copy_task_id": copy_task["task_id"],
        "designer_task_id": designer["task_id"],
    })

    body = (
        "Monthly rent is PHP 85,000. "
        "Contact MRHOMES for viewing."
    )

    content_hash = hashlib.sha256(
        body.encode("utf-8")
    ).hexdigest()

    store.add_content_version_as_current({
        "content_id": content_id,
        "content_version": 1,
        "content_body": body,
        "content_hash": content_hash,
        "hash_algorithm": "SHA-256",
        "created_by": "06",
    })

    store.update_content_status(
        content_id,
        1,
        "REVIEW_READY",
    )

    store.update_content_workflow(
        content_id,
        workflow_status="REVIEW_READY",
        current_version=1,
        designer_handoff={
            "agent_id": "07",
            "task_id": designer["task_id"],
            "content_version": 1,
        },
    )

    return content_id


def seed_provided_fact(store):
    source_id = "SOURCE_PHASE2F_TEST"

    store.register_data_source({
        "source_id": source_id,
        "source_name": "Phase 2-F Test Source",
        "source_type": "TEST",
        "source_uri": "test://phase2f",
        "trust_level": "PROVIDED",
        "verification_required": True,
        "enabled": True,
        "metadata": {
            "phase": "2-F",
        },
    })

    payload = {
        "external_listing_id": "L-PHASE2F",
        "monthly_rent": 85000,
        "currency": "PHP",
    }

    payload_hash = hashlib.sha256(
        repr(
            sorted(
                payload.items()
            )
        ).encode("utf-8")
    ).hexdigest()

    ingestion_id = "INGEST_PHASE2F_001"

    store.add_raw_ingestion_record({
        "ingestion_id": ingestion_id,
        "connector_id": "CONNECTOR_PHASE2F_TEST",
        "source_id": source_id,
        "external_record_id": "L-PHASE2F",
        "source_reference": "test://phase2f/L-PHASE2F",
        "payload": payload,
        "payload_hash": payload_hash,
        "verification_status": "PROVIDED",
        "retrieved_at": store._now(),
        "ingested_at": store._now(),
    })

    fact_id = "FACT_PHASE2F_RENT"
    fact_value = "85000"
    fact_hash = hashlib.sha256(
        fact_value.encode("utf-8")
    ).hexdigest()

    store.add_fact_version({
        "fact_id": fact_id,
        "fact_version": 1,
        "fact_key": "monthly_rent",
        "fact_value": fact_value,
        "fact_hash": fact_hash,
        "hash_algorithm": "SHA-256",
        "source_type": "TEST",
        "source_ref": source_id,
        "verification_status": "PROVIDED",
        "status": "CURRENT",
        "created_by": "PHASE2F_TEST",
        "created_at": store._now(),
    })

    store.bind_raw_ingestion_to_fact(
        ingestion_id,
        fact_id,
        1,
        "PROVIDED",
        verified_by="SOURCE_POLICY",
        verification_note="Provided source evidence",
    )

    return fact_id


def run_worker(db_path):
    from memory_store import MemoryStore
    from fact_binding_service import (
        FactBindingService,
    )

    store = MemoryStore(db_path)
    service = FactBindingService(store)

    content_id = seed_review_ready_content(
        store
    )

    fact_id = seed_provided_fact(
        store
    )

    factual = service.create_claim(
        content_id,
        {
            "claim_id":
                "CLAIM_PHASE2F_RENT",
            "claim_text":
                "Monthly rent is PHP 85,000.",
            "claim_type":
                "FACTUAL",
            "requires_evidence":
                True,
            "created_by_agent_id":
                "06",
        },
    )

    require(
        factual["status"] == "DRAFT"
        and factual["content_version"] == 1
        and factual["requires_evidence"] is True,
        "PHASE2F_CLAIM_CREATE_PASS",
    )

    ready_blocked = False

    try:
        service.mark_claim_ready(
            factual["claim_id"]
        )
    except ValueError as exc:
        ready_blocked = (
            str(exc)
            == "CONTENT_CLAIM_EVIDENCE_REQUIRED"
        )

    require(
        ready_blocked,
        "PHASE2F_EVIDENCE_REQUIRED_GATE_PASS",
    )

    binding = service.bind_fact(
        factual["claim_id"],
        fact_id,
        1,
    )

    claim_after_bind = store.get_content_claim(
        factual["claim_id"]
    )

    require(
        binding["idempotent"] is False
        and claim_after_bind["status"] == "BOUND",
        "PHASE2F_FACT_BIND_PASS",
    )

    claim_bindings = (
        store.list_content_claim_fact_bindings(
            factual["claim_id"]
        )
    )

    content_bindings = (
        store.list_content_fact_bindings(
            content_id,
            1,
        )
    )

    require(
        len(claim_bindings) == 1
        and len(content_bindings) == 1
        and claim_bindings[0]["fact_hash"]
            == content_bindings[0]["fact_hash"],
        "PHASE2F_DUAL_BINDING_INTEGRITY_PASS",
    )

    repeated = service.bind_fact(
        factual["claim_id"],
        fact_id,
        1,
    )

    require(
        repeated["idempotent"] is True
        and len(
            store.list_content_claim_fact_bindings(
                factual["claim_id"]
            )
        ) == 1,
        "PHASE2F_BINDING_IDEMPOTENCY_PASS",
    )

    ready = service.mark_claim_ready(
        factual["claim_id"]
    )

    require(
        ready["claim"]["status"] == "READY"
        and ready["evidence_valid"] is True
        and ready["evidence"][0]["provenance"][0][
            "source_id"
        ] == "SOURCE_PHASE2F_TEST",
        "PHASE2F_PROVENANCE_TRACE_PASS",
    )

    non_factual = service.create_claim(
        content_id,
        {
            "claim_id":
                "CLAIM_PHASE2F_CTA",
            "claim_text":
                "Contact MRHOMES for viewing.",
            "claim_type":
                "NON_FACTUAL",
            "requires_evidence":
                False,
        },
    )

    non_factual_ready = (
        service.mark_claim_ready(
            non_factual["claim_id"]
        )
    )

    require(
        non_factual_ready["claim"]["status"]
            == "READY"
        and
        non_factual_ready["binding_count"] == 0,
        "PHASE2F_NON_FACTUAL_NO_EVIDENCE_PASS",
    )

    evidence = service.prepare_for_qa(
        content_id
    )

    require(
        evidence["ready_for_qa"] is True
        and evidence["claim_count"] == 2
        and evidence["factual_claim_count"] == 1
        and evidence[
            "covered_factual_claim_count"
        ] == 1
        and evidence["coverage_ratio"] == 1.0,
        "PHASE2F_CONTENT_EVIDENCE_COVERAGE_PASS",
    )

    # A factual claim cannot opt out of evidence.
    factual_optout_blocked = False

    try:
        service.create_claim(
            content_id,
            {
                "claim_id":
                    "CLAIM_PHASE2F_OPT_OUT",
                "claim_text":
                    "Unsupported factual claim.",
                "claim_type":
                    "FACTUAL",
                "requires_evidence":
                    False,
            },
        )
    except ValueError as exc:
        factual_optout_blocked = (
            str(exc)
            == "FACTUAL_CLAIM_REQUIRES_EVIDENCE"
        )

    require(
        factual_optout_blocked,
        "PHASE2F_FACTUAL_OPT_OUT_BLOCK_PASS",
    )

    # PROVIDED fact without provenance must fail closed.
    no_prov_value = "91000"
    no_prov_hash = hashlib.sha256(
        no_prov_value.encode("utf-8")
    ).hexdigest()

    store.add_fact_version({
        "fact_id": "FACT_PHASE2F_NO_PROVENANCE",
        "fact_version": 1,
        "fact_key": "monthly_rent",
        "fact_value": no_prov_value,
        "fact_hash": no_prov_hash,
        "source_type": "TEST",
        "source_ref": "SOURCE_PHASE2F_TEST",
        "verification_status": "PROVIDED",
        "status": "CURRENT",
        "created_by": "PHASE2F_TEST",
        "created_at": store._now(),
    })

    no_prov_claim = service.create_claim(
        content_id,
        {
            "claim_id":
                "CLAIM_PHASE2F_NO_PROV",
            "claim_text":
                "Monthly rent is PHP 91,000.",
            "claim_type":
                "FACTUAL",
        },
    )

    provenance_blocked = False

    try:
        service.bind_fact(
            no_prov_claim["claim_id"],
            "FACT_PHASE2F_NO_PROVENANCE",
            1,
        )
    except ValueError as exc:
        provenance_blocked = (
            str(exc)
            == "CONTENT_CLAIM_FACT_PROVENANCE_REQUIRED"
        )

    require(
        provenance_blocked,
        "PHASE2F_PROVENANCE_REQUIRED_GATE_PASS",
    )

    # Unverified facts cannot be bound.
    unverified_value = "70000"
    unverified_hash = hashlib.sha256(
        unverified_value.encode("utf-8")
    ).hexdigest()

    store.add_fact_version({
        "fact_id": "FACT_PHASE2F_UNVERIFIED",
        "fact_version": 1,
        "fact_key": "monthly_rent",
        "fact_value": unverified_value,
        "fact_hash": unverified_hash,
        "source_type": "TEST",
        "source_ref": "SOURCE_PHASE2F_TEST",
        "verification_status": "UNVERIFIED",
        "status": "CURRENT",
        "created_by": "PHASE2F_TEST",
        "created_at": store._now(),
    })

    untrusted_blocked = False

    try:
        service.bind_fact(
            no_prov_claim["claim_id"],
            "FACT_PHASE2F_UNVERIFIED",
            1,
        )
    except ValueError as exc:
        untrusted_blocked = (
            str(exc)
            == "CONTENT_CLAIM_FACT_NOT_TRUSTED"
        )

    require(
        untrusted_blocked,
        "PHASE2F_UNTRUSTED_FACT_BLOCK_PASS",
    )

    stale_blocked = False

    try:
        store.create_content_claim({
            "claim_id":
                "CLAIM_PHASE2F_STALE",
            "content_id":
                content_id,
            "content_version":
                99,
            "claim_text":
                "Stale version claim",
            "claim_type":
                "FACTUAL",
        })
    except ValueError as exc:
        stale_blocked = (
            str(exc)
            == "CONTENT_CLAIM_STALE_CONTENT_VERSION"
        )

    require(
        stale_blocked,
        "PHASE2F_STALE_CONTENT_GATE_PASS",
    )

    metrics = store.get_persistence_metrics()

    require(
        metrics["counts"]["content_claims"] >= 3
        and
        metrics["counts"]["claim_fact_bindings"] == 1,
        "PHASE2F_PERSISTENCE_METRICS_PASS",
    )

    # API surface.
    import api as api_module

    original_store = api_module.memory_store

    try:
        api_module.memory_store = store
        client = api_module.app.test_client()

        response = client.post(
            f"/api/content-workflows/{content_id}/claims",
            json={
                "claim_id":
                    "CLAIM_PHASE2F_API",
                "claim_text":
                    "Learn more about this listing.",
                "claim_type":
                    "NON_FACTUAL",
                "requires_evidence":
                    False,
            },
        )

        body = response.get_json()

        require(
            response.status_code == 201
            and body["ok"] is True
            and body["claim"]["status"]
                == "DRAFT",
            "PHASE2F_CLAIM_API_CREATE_PASS",
        )

        response = client.post(
            "/api/content-claims/CLAIM_PHASE2F_API/ready"
        )

        body = response.get_json()

        require(
            response.status_code == 200
            and body["ok"] is True
            and body["evidence"]["claim"]["status"]
                == "READY",
            "PHASE2F_CLAIM_API_READY_PASS",
        )

        response = client.get(
            f"/api/content-workflows/{content_id}/evidence"
        )

        body = response.get_json()

        require(
            response.status_code == 200
            and body["ok"] is True
            and body["evidence"]["ready_for_qa"]
                is False,
            "PHASE2F_EVIDENCE_API_FAIL_CLOSED_PASS",
        )

        # The deliberately unbound no-provenance claim keeps
        # the content fail-closed, which is the expected result.

    finally:
        api_module.memory_store = original_store

    print("PHASE2F_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = (
            Path(temp_dir)
            /
            "phase2f_test.db"
        )

        result = subprocess.run(
            [
                sys.executable,
                str(
                    Path(__file__).resolve()
                ),
                "--worker",
                str(db_path),
            ],
            text=True,
        )

        require(
            result.returncode == 0,
            "PHASE2F_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE2F_FACT_BINDING_HARDENING_PASS = True"
    )


if __name__ == "__main__":
    if (
        len(sys.argv) == 3
        and
        sys.argv[1] == "--worker"
    ):
        run_worker(
            Path(
                sys.argv[2]
            )
        )
    else:
        run_parent()
