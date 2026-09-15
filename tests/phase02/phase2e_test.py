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
        "campaign_id": "CAMPAIGN_PHASE2E_TEST",
        "title": "Creative Asset Campaign",
        "objective": "Validate Phase 2-E",
        "status": "DRAFT",
        "priority": "HIGH",
        "owner_agent_id": "01",
        "created_by": "TEST",
    })

    source_task = store.create_campaign_task({
        "task_id": "TASK_PHASE2E_BRIEF",
        "campaign_id": campaign["campaign_id"],
        "title": "Campaign Brief Source",
        "assigned_agent_id": "01",
        "status": "DONE",
    })

    brief = store.create_campaign_brief({
        "brief_id": "BRIEF_PHASE2E_TEST",
        "campaign_id": campaign["campaign_id"],
        "title": "Creative Asset Brief",
        "objective": "Promote a verified property listing",
        "target_audience": {"segment": "renters"},
        "key_message": "Verified listing",
        "channels": ["INSTAGRAM"],
        "call_to_action": "View listing",
        "constraints": {"invent_facts": False},
        "success_metrics": {"review_ready": True},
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
        "task_id": "TASK_PHASE2E_PLAN",
        "campaign_id": campaign["campaign_id"],
        "title": "Planner",
        "assigned_agent_id": "05",
        "status": "DONE",
    })
    copy_task = store.create_campaign_task({
        "task_id": "TASK_PHASE2E_COPY",
        "campaign_id": campaign["campaign_id"],
        "title": "Copy",
        "assigned_agent_id": "06",
        "status": "DONE",
        "depends_on": [planner["task_id"]],
    })
    designer = store.create_campaign_task({
        "task_id": "TASK_PHASE2E_DESIGN",
        "campaign_id": campaign["campaign_id"],
        "title": "Designer",
        "assigned_agent_id": "07",
        "status": "DONE",
        "depends_on": [copy_task["task_id"]],
    })

    content_id = "CONTENT_PHASE2E_TEST"
    store.create_content_workflow({
        "content_id": content_id,
        "campaign_id": campaign["campaign_id"],
        "brief_id": brief["brief_id"],
        "title": "Instagram Property Post",
        "channel": "INSTAGRAM",
        "planner_task_id": planner["task_id"],
        "copy_task_id": copy_task["task_id"],
        "designer_task_id": designer["task_id"],
    })

    body = "Verified property marketing copy."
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


def run_worker(db_path):
    from memory_store import MemoryStore
    from creative_asset_service import CreativeAssetService

    store = MemoryStore(db_path)
    service = CreativeAssetService(store)

    content_id = seed_review_ready_content(store)

    brief = service.create_creative_brief(
        content_id,
        {
            "creative_brief_id": "CREATIVE_PHASE2E_001",
            "visual_direction": {
                "style": "clean property editorial",
                "focus": "verified listing",
            },
            "required_assets": [
                {
                    "asset_id": "ASSET_PHASE2E_001",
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
            "dimensions": {
                "feed": "1080x1350",
            },
            "prompt_guidance":
                "Use only verified property information.",
        },
    )

    require(
        brief["status"] == "DRAFT"
        and brief["source_content_version"] == 1,
        "PHASE2E_CREATIVE_BRIEF_CREATE_PASS",
    )

    blocked = False
    try:
        store.create_creative_brief({
            "creative_brief_id": "CREATIVE_PHASE2E_STALE",
            "content_id": content_id,
            "source_content_version": 99,
        })
    except ValueError as exc:
        blocked = (
            str(exc)
            == "CREATIVE_BRIEF_STALE_CONTENT_VERSION"
        )
    require(
        blocked,
        "PHASE2E_STALE_CONTENT_GATE_PASS",
    )

    ready = service.mark_ready(
        brief["creative_brief_id"]
    )
    require(
        ready["status"] == "READY",
        "PHASE2E_CREATIVE_BRIEF_READY_PASS",
    )

    asset_result = service.provision_asset_requests(
        ready["creative_brief_id"]
    )
    require(
        asset_result["asset_count"] == 1
        and asset_result["assets"][0]["status"]
            == "REQUESTED",
        "PHASE2E_ASSET_REQUEST_PASS",
    )

    asset = asset_result["assets"][0]
    require(
        asset["content_id"] == content_id
        and asset["source_content_version"] == 1
        and asset["asset_type"] == "IMAGE",
        "PHASE2E_ASSET_PROVENANCE_PASS",
    )

    generating = store.update_marketing_asset_status(
        asset["asset_id"],
        "GENERATING",
        provider="PHASE2E_TEST_PROVIDER",
    )
    generated = store.update_marketing_asset_status(
        asset["asset_id"],
        "GENERATED",
        checksum="sha256:test",
        mime_type="image/png",
    )
    require(
        generating["status"] == "GENERATING"
        and generated["status"] == "GENERATED",
        "PHASE2E_ASSET_LIFECYCLE_PASS",
    )

    transition_blocked = False
    try:
        store.update_marketing_asset_status(
            asset["asset_id"],
            "REQUESTED",
        )
    except ValueError as exc:
        transition_blocked = (
            str(exc)
            == "ASSET_STATUS_TRANSITION_BLOCKED"
        )
    require(
        transition_blocked,
        "PHASE2E_ASSET_TRANSITION_FAIL_CLOSED_PASS",
    )

    repeat = service.provision_asset_requests(
        ready["creative_brief_id"]
    )
    require(
        repeat["asset_count"] == 1
        and len(
            store.list_marketing_assets(
                creative_brief_id=
                    ready["creative_brief_id"]
            )
        ) == 1,
        "PHASE2E_ASSET_IDEMPOTENCY_PASS",
    )

    # Version supersede.
    store.update_content_workflow(
        content_id,
        workflow_status="REVIEW_READY",
        current_version=1,
    )
    brief2 = service.create_creative_brief(
        content_id,
        {
            "creative_brief_id": "CREATIVE_PHASE2E_002",
            "visual_direction": {"style": "alternate"},
            "required_assets": [
                {
                    "asset_type": "THUMBNAIL",
                    "asset_role": "ALT",
                }
            ],
        },
    )
    service.mark_ready(brief2["creative_brief_id"])
    old = store.get_creative_brief(
        "CREATIVE_PHASE2E_001"
    )
    require(
        old["status"] == "SUPERSEDED",
        "PHASE2E_CREATIVE_VERSION_SUPERSEDE_PASS",
    )

    metrics = store.get_persistence_metrics()
    require(
        metrics["counts"]["creative_briefs"] == 2
        and metrics["counts"]["marketing_assets"] == 1,
        "PHASE2E_PERSISTENCE_METRICS_PASS",
    )

    # API regression.
    import api as api_module
    original_store = api_module.memory_store
    try:
        api_module.memory_store = store
        client = api_module.app.test_client()

        response = client.get(
            "/api/creative-briefs/CREATIVE_PHASE2E_002"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["creative_brief"]["status"]
                == "READY",
            "PHASE2E_CREATIVE_API_SNAPSHOT_PASS",
        )

        response = client.get(
            "/api/creative-briefs/CREATIVE_PHASE2E_001/assets"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["count"] == 1,
            "PHASE2E_ASSET_API_LIST_PASS",
        )
    finally:
        api_module.memory_store = original_store

    print("PHASE2E_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase2e_test.db"
        result = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--worker",
                str(db_path),
            ],
            text=True,
        )
        require(
            result.returncode == 0,
            "PHASE2E_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE2E_CREATIVE_BRIEF_ASSET_MODEL_PASS = True"
    )


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        run_worker(Path(sys.argv[2]))
    else:
        run_parent()
