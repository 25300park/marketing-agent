# -*- coding: utf-8 -*-
import subprocess
import sys
import tempfile
from pathlib import Path


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= True")


def prepare_approved_content(store):
    from phase2h_test import (
        seed_evidence_ready_content,
        create_qa_decision,
    )
    from ceo_approval_service import (
        CEOApprovalService,
    )

    content_id, _ = seed_evidence_ready_content(
        store
    )

    qa = create_qa_decision(
        store,
        content_id,
        "QA_PHASE2I_PASS",
        "PASS",
        "Phase 2-I evidence valid.",
    )

    ceo = CEOApprovalService(store)
    request = ceo.create_approval(
        qa["review_id"],
        {
            "approval_id": "CEO_PHASE2I_APPROVED",
            "actor": "CEO",
        },
    )
    approval = ceo.decide(
        request["approval_id"],
        approved=True,
        actor="CEO",
        note="Approved for publisher job.",
    )

    return content_id, approval, ceo


def prepare_ready_asset(store, content_id):
    from creative_asset_service import (
        CreativeAssetService,
    )

    service = CreativeAssetService(store)

    brief = service.create_creative_brief(
        content_id,
        {
            "creative_brief_id":
                "CREATIVE_PHASE2I_001",
            "visual_direction": {
                "style": "clean property editorial",
            },
            "required_assets": [
                {
                    "asset_id":
                        "ASSET_PHASE2I_001",
                    "asset_type": "IMAGE",
                    "asset_role": "FEED_MAIN",
                    "width": 1080,
                    "height": 1350,
                }
            ],
            "brand_rules": {
                "brand": "MRHOMES",
                "invent_facts": False,
            },
        },
    )
    brief = service.mark_ready(
        brief["creative_brief_id"]
    )

    result = service.provision_asset_requests(
        brief["creative_brief_id"]
    )
    asset = result["assets"][0]

    store.update_marketing_asset_status(
        asset["asset_id"],
        "GENERATING",
        provider="PHASE2I_TEST",
    )
    store.update_marketing_asset_status(
        asset["asset_id"],
        "GENERATED",
        checksum="sha256:phase2i-test",
        mime_type="image/png",
    )
    asset = store.update_marketing_asset_status(
        asset["asset_id"],
        "READY",
        storage_uri="storage://phase2i/asset.png",
        public_url="https://example.invalid/asset.png",
    )
    return asset


def run_worker(db_path):
    from memory_store import MemoryStore
    from publisher_job_service import (
        PublisherJobService,
    )

    store = MemoryStore(db_path)
    content_id, approval, ceo = (
        prepare_approved_content(store)
    )
    asset = prepare_ready_asset(
        store,
        content_id,
    )

    service = PublisherJobService(store)

    job = service.create_job(
        approval["approval_id"],
        {
            "job_id": "PUB_PHASE2I_001",
            "channel": "INSTAGRAM",
            "target_ref": "MRHOMES_IG",
            "asset_ids": [asset["asset_id"]],
            "metadata": {
                "purpose": "preview only",
            },
        },
    )

    require(
        job["status"] == "READY"
        and job["publisher_agent_id"] == "10"
        and job["content_id"] == content_id
        and job["approval_id"]
            == approval["approval_id"],
        "PHASE2I_PUBLISHER_JOB_CREATE_PASS",
    )

    require(
        job["approval_snapshot"]["status"]
            == "APPROVED"
        and job["content_snapshot"]["content_hash"]
            == approval["content_hash"]
        and job["asset_snapshot"][0]["asset_id"]
            == asset["asset_id"],
        "PHASE2I_SNAPSHOT_BINDING_PASS",
    )

    require(
        job["preview_payload"]["adapter"]
            == "META_INSTAGRAM"
        and job["preview_payload"]["execute"]
            is False
        and job["preview_payload"]["body"][
            "published"
        ] is False
        and len(job["preview_payload_hash"]) == 64,
        "PHASE2I_PREVIEW_PAYLOAD_PASS",
    )

    repeat = service.create_job(
        approval["approval_id"],
        {
            "job_id": "PUB_PHASE2I_OTHER",
            "channel": "INSTAGRAM",
            "target_ref": "MRHOMES_IG",
            "asset_ids": [asset["asset_id"]],
        },
    )
    require(
        repeat["idempotent"] is True
        and repeat["job_id"]
            == "PUB_PHASE2I_001",
        "PHASE2I_JOB_IDEMPOTENCY_PASS",
    )

    valid = service.validate_job(
        job["job_id"]
    )
    require(
        valid["valid"] is True
        and valid["reason"]
            == "PUBLISHER_JOB_VALID",
        "PHASE2I_JOB_VALIDATION_PASS",
    )

    preview_ready = service.mark_preview_ready(
        job["job_id"]
    )
    require(
        preview_ready["status"]
            == "PREVIEW_READY"
        and preview_ready["preview_ready_at"],
        "PHASE2I_PREVIEW_READY_PASS",
    )

    instagram_asset_gate = False
    try:
        service.create_job(
            approval["approval_id"],
            {
                "job_id":
                    "PUB_PHASE2I_NO_ASSET",
                "channel": "INSTAGRAM",
                "target_ref": "MRHOMES_IG_2",
                "asset_ids": [],
            },
        )
    except ValueError as exc:
        instagram_asset_gate = (
            str(exc)
            == "PUBLISHER_INSTAGRAM_ASSET_REQUIRED"
        )
    require(
        instagram_asset_gate,
        "PHASE2I_INSTAGRAM_ASSET_GATE_PASS",
    )

    # PENDING CEO approval cannot create a publisher job.
    from phase2h_test import create_qa_decision
    qa_pending = create_qa_decision(
        store,
        content_id,
        "QA_PHASE2I_PENDING_CEO",
        "PASS",
        "Valid but CEO has not decided.",
    )
    pending = ceo.create_approval(
        qa_pending["review_id"],
        {
            "approval_id":
                "CEO_PHASE2I_PENDING",
        },
    )

    approval_gate = False
    try:
        service.create_job(
            pending["approval_id"],
            {
                "job_id":
                    "PUB_PHASE2I_PENDING",
                "channel": "FACEBOOK",
                "target_ref": "MRHOMES_FB",
            },
        )
    except ValueError as exc:
        approval_gate = (
            str(exc)
            == "PUBLISHER_JOB_REQUIRES_APPROVED_CEO"
        )
    require(
        approval_gate,
        "PHASE2I_CEO_APPROVAL_GATE_PASS",
    )

    # Create a second approved job for API coverage.
    qa_api = create_qa_decision(
        store,
        content_id,
        "QA_PHASE2I_API",
        "PASS",
        "API publisher job evidence valid.",
    )
    api_req = ceo.create_approval(
        qa_api["review_id"],
        {
            "approval_id": "CEO_PHASE2I_API",
        },
    )
    api_approval = ceo.decide(
        api_req["approval_id"],
        approved=True,
        actor="CEO",
    )

    import api as api_module

    original_store = api_module.memory_store
    try:
        api_module.memory_store = store
        client = api_module.app.test_client()

        response = client.post(
            "/api/ceo-approvals/"
            + api_approval["approval_id"]
            + "/publisher-jobs",
            json={
                "job_id": "PUB_PHASE2I_API",
                "channel": "FACEBOOK",
                "target_ref": "MRHOMES_FB",
            },
        )
        body = response.get_json()
        require(
            response.status_code == 201
            and body["ok"] is True
            and body["job"]["status"] == "READY"
            and body["job"]["preview_payload"][
                "execute"
            ] is False,
            "PHASE2I_PUBLISHER_API_CREATE_PASS",
        )

        response = client.get(
            "/api/publisher-jobs/"
            "PUB_PHASE2I_API/validate"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["valid"] is True,
            "PHASE2I_PUBLISHER_API_VALIDATE_PASS",
        )

        response = client.post(
            "/api/publisher-jobs/"
            "PUB_PHASE2I_API/preview-ready"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["job"]["status"]
                == "PREVIEW_READY",
            "PHASE2I_PUBLISHER_API_PREVIEW_PASS",
        )

        response = client.get(
            "/api/publisher-jobs"
            f"?content_id={content_id}"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["count"] >= 2,
            "PHASE2I_PUBLISHER_API_LIST_PASS",
        )

    finally:
        api_module.memory_store = original_store

    # Revocation after job creation invalidates execution authorization.
    ceo.revoke(
        api_approval["approval_id"],
        actor="CEO",
        note="Revoke after publisher job creation.",
    )
    revoked_validation = service.validate_job(
        "PUB_PHASE2I_API"
    )
    require(
        revoked_validation["valid"] is False
        and revoked_validation["reason"]
            == "PUBLISHER_JOB_REQUIRES_APPROVED_CEO",
        "PHASE2I_REVOKE_FAIL_CLOSED_PASS",
    )

    cancelled = service.cancel_job(
        job["job_id"],
        "Campaign stopped.",
    )
    require(
        cancelled["status"] == "CANCELLED"
        and cancelled["metadata"]["cancel_reason"]
            == "Campaign stopped.",
        "PHASE2I_JOB_CANCEL_PASS",
    )

    cancelled_validation = service.validate_job(
        job["job_id"]
    )
    require(
        cancelled_validation["valid"] is False
        and cancelled_validation["reason"]
            == "PUBLISHER_JOB_CANCELLED",
        "PHASE2I_CANCEL_FAIL_CLOSED_PASS",
    )

    metrics = store.get_persistence_metrics()
    require(
        metrics["counts"]["publisher_jobs"] >= 2,
        "PHASE2I_PERSISTENCE_METRICS_PASS",
    )

    print("PHASE2I_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = (
            Path(temp_dir)
            / "phase2i_test.db"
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
            "PHASE2I_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE2I_PUBLISHER_JOB_MODEL_PASS = True"
    )


if __name__ == "__main__":
    if (
        len(sys.argv) >= 3
        and sys.argv[1] == "--worker"
    ):
        run_worker(sys.argv[2])
    else:
        run_parent()
