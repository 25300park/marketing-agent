# -*- coding: utf-8 -*-
import subprocess
import sys
import tempfile
from pathlib import Path


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= True")


def fake_executor(agent_id, prompt):
    outputs = {
        "05": "PLAN: verified BGC rental carousel",
        "06": "COPY: Verified BGC rental options. Contact MRHOMES for current availability.",
        "07": "DESIGN HANDOFF: property-led carousel, clean CTA, no invented facts.",
    }
    return outputs[agent_id]


def run_worker(db_path):
    from memory_store import MemoryStore
    from campaign_brief_service import CampaignBriefService
    from campaign_workflow_orchestrator import (
        CampaignWorkflowOrchestrator,
    )
    from content_production_service import (
        ContentProductionService,
    )

    store = MemoryStore(db_path)
    brief_service = CampaignBriefService(store)
    content_service = ContentProductionService(store)

    campaign = store.create_campaign({
        "campaign_id": "CAMPAIGN_PHASE2D_TEST",
        "title": "BGC Rental Content",
        "objective": "Produce review-ready marketing content",
        "status": "DRAFT",
        "priority": "HIGH",
        "owner_agent_id": "01",
        "created_by": "CEO",
    })

    brief = brief_service.create_brief(
        campaign["campaign_id"],
        {
            "brief_id": "BRIEF_PHASE2D_READY",
            "title": "Verified BGC Rentals",
            "objective": "Generate qualified rental inquiries",
            "target_audience": {"segment": "BGC renters"},
            "key_message": "Verified listings only",
            "channels": ["INSTAGRAM"],
            "call_to_action": "Contact MRHOMES",
            "constraints": {"verified_data_only": True},
            "success_metrics": {"qualified_leads": 5},
        },
    )
    brief = brief_service.mark_ready(
        brief["brief_id"]
    )

    provisioned = (
        content_service
        .provision_from_ready_brief(
            campaign["campaign_id"],
            brief["brief_id"],
            {
                "content_id": "CONTENT_PHASE2D_001",
                "title": "BGC Rental Carousel",
                "channel": "INSTAGRAM",
                "content_type": "CAROUSEL",
                "priority": "HIGH",
            },
        )
    )

    workflow = provisioned["workflow"]
    require(
        workflow["workflow_status"] == "PLANNED"
        and provisioned["tasks"]["planner"][
            "assigned_agent_id"
        ] == "05"
        and provisioned["tasks"]["copy"][
            "assigned_agent_id"
        ] == "06"
        and provisioned["tasks"]["designer"][
            "assigned_agent_id"
        ] == "07",
        "PHASE2D_CONTENT_PIPELINE_PROVISION_PASS",
    )

    require(
        provisioned["tasks"]["copy"]["depends_on"]
            == ["CONTENT_PHASE2D_001:PLAN"]
        and provisioned["tasks"]["designer"][
            "depends_on"
        ] == ["CONTENT_PHASE2D_001:COPY"],
        "PHASE2D_AGENT_HANDOFF_DEPENDENCY_PASS",
    )

    not_ready = brief_service.create_brief(
        campaign["campaign_id"],
        {
            "brief_id": "BRIEF_PHASE2D_DRAFT",
            "objective": "Draft only",
            "target_audience": {"segment": "test"},
            "key_message": "Draft",
            "channels": ["BLOG"],
        },
    )

    blocked = False
    try:
        content_service.provision_from_ready_brief(
            campaign["campaign_id"],
            not_ready["brief_id"],
            {
                "content_id": "CONTENT_PHASE2D_BLOCKED",
                "title": "Blocked",
                "channel": "BLOG",
            },
        )
    except ValueError as exc:
        blocked = (
            str(exc)
            == "CONTENT_REQUIRES_READY_BRIEF"
        )
    require(
        blocked,
        "PHASE2D_READY_BRIEF_GATE_PASS",
    )

    orchestrator = CampaignWorkflowOrchestrator(
        store,
        fake_executor,
    )

    orchestrator.start_campaign(
        campaign["campaign_id"]
    )

    first = orchestrator.run_next(
        campaign["campaign_id"]
    )
    require(
        first["ok"] is True
        and store.get_campaign_task(
            "CONTENT_PHASE2D_001:PLAN"
        )["status"] == "DONE"
        and store.get_campaign_task(
            "CONTENT_PHASE2D_001:COPY"
        )["status"] == "READY",
        "PHASE2D_PLANNER_TO_COPY_PASS",
    )

    synced = content_service.sync_from_tasks(
        "CONTENT_PHASE2D_001"
    )
    require(
        synced["plan"]["agent_id"] == "05"
        and synced["workflow_status"]
            == "PRODUCING",
        "PHASE2D_PLAN_CAPTURE_PASS",
    )

    orchestrator.run_next(
        campaign["campaign_id"]
    )
    synced = content_service.sync_from_tasks(
        "CONTENT_PHASE2D_001"
    )
    latest = store.get_content_object(
        "CONTENT_PHASE2D_001"
    )

    require(
        synced["workflow_status"] == "DRAFT"
        and synced["current_version"] == 1
        and latest["content_version"] == 1
        and latest["created_by"] == "06"
        and "Verified BGC rental options"
            in latest["content_body"],
        "PHASE2D_COPY_VERSION_PASS",
    )

    # Sync is idempotent: same task output must not create another version.
    content_service.sync_from_tasks(
        "CONTENT_PHASE2D_001"
    )
    require(
        store.get_next_content_version(
            "CONTENT_PHASE2D_001"
        ) == 2,
        "PHASE2D_SYNC_IDEMPOTENCY_PASS",
    )

    orchestrator.run_next(
        campaign["campaign_id"]
    )
    synced = content_service.sync_from_tasks(
        "CONTENT_PHASE2D_001"
    )
    current = store.get_content_object(
        "CONTENT_PHASE2D_001",
        1,
    )

    require(
        synced["workflow_status"] == "REVIEW_READY"
        and synced["designer_handoff"]["agent_id"]
            == "07"
        and current["status"] == "REVIEW_READY",
        "PHASE2D_DESIGNER_REVIEW_READY_PASS",
    )

    metrics = store.get_persistence_metrics()
    require(
        metrics["counts"]["content_workflows"] == 1,
        "PHASE2D_PERSISTENCE_METRICS_PASS",
    )

    import api as api_module

    original_store = api_module.memory_store
    try:
        api_module.memory_store = store
        client = api_module.app.test_client()

        response = client.get(
            "/api/content-workflows/CONTENT_PHASE2D_001"
        )
        body = response.get_json()

        require(
            response.status_code == 200
            and body["ok"] is True
            and body["workflow"]["workflow_status"]
                == "REVIEW_READY"
            and body["content"]["content_version"] == 1,
            "PHASE2D_CONTENT_API_SNAPSHOT_PASS",
        )

        response = client.get(
            "/api/campaigns/CAMPAIGN_PHASE2D_TEST/content-workflows"
        )
        body = response.get_json()

        require(
            response.status_code == 200
            and body["ok"] is True
            and body["count"] == 1,
            "PHASE2D_CONTENT_API_LIST_PASS",
        )
    finally:
        api_module.memory_store = original_store

    print("PHASE2D_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase2d_test.db"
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
            "PHASE2D_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE2D_CONTENT_PRODUCTION_WORKFLOW_PASS = True"
    )


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        run_worker(Path(sys.argv[2]))
    else:
        run_parent()
