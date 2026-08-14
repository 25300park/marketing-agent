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
    from campaign_brief_service import CampaignBriefService

    store = MemoryStore(db_path)
    service = CampaignBriefService(store)

    campaign = store.create_campaign({
        "campaign_id": "CAMPAIGN_PHASE2C_TEST",
        "title": "BGC Rental Campaign",
        "objective": "Generate qualified rental leads",
        "status": "DRAFT",
        "priority": "HIGH",
        "owner_agent_id": "01",
        "created_by": "CEO",
    })

    source_task = store.create_campaign_task({
        "task_id": "TASK_PHASE2C_CMO",
        "campaign_id": campaign["campaign_id"],
        "title": "CMO campaign brief",
        "assigned_agent_id": "01",
        "status": "DONE",
        "output": {"type": "CMO_BRIEF"},
    })

    cmo_output = {
        "title": "BGC Verified Rental Push",
        "objective": "Generate qualified BGC rental inquiries",
        "target_audience": {
            "segment": "BGC condo renters",
            "language": ["EN", "KO"],
        },
        "key_message": "Promote verified available listings only",
        "channels": ["BLOG", "FACEBOOK", "INSTAGRAM"],
        "call_to_action": "Contact MRHOMES for current availability",
        "constraints": {
            "verified_data_only": True,
        },
        "success_metrics": {
            "qualified_leads": 10,
        },
    }

    brief1 = service.create_from_cmo_output(
        campaign["campaign_id"],
        cmo_output,
        brief_id="BRIEF_PHASE2C_001",
        source_task_id=source_task["task_id"],
    )

    require(
        brief1["version"] == 1
        and brief1["status"] == "DRAFT"
        and brief1["verification_required"] is True
        and brief1["source_task_id"] == "TASK_PHASE2C_CMO",
        "PHASE2C_BRIEF_CREATE_PASS",
    )

    ready1 = service.mark_ready(brief1["brief_id"])
    require(
        ready1["status"] == "READY",
        "PHASE2C_BRIEF_READY_PASS",
    )

    incomplete = service.create_brief(
        campaign["campaign_id"],
        {
            "brief_id": "BRIEF_PHASE2C_INCOMPLETE",
            "objective": "Incomplete brief",
            "target_audience": {"segment": "test"},
            "key_message": "Missing channels",
            "channels": [],
        },
    )

    blocked = False
    try:
        service.mark_ready(incomplete["brief_id"])
    except ValueError as exc:
        blocked = str(exc).startswith(
            "CAMPAIGN_BRIEF_NOT_READY:"
        )
    require(
        blocked,
        "PHASE2C_INCOMPLETE_READY_BLOCK_PASS",
    )

    brief2 = service.create_from_cmo_output(
        campaign["campaign_id"],
        dict(cmo_output, key_message="Version 2 message"),
        brief_id="BRIEF_PHASE2C_002",
        source_task_id=source_task["task_id"],
    )
    ready2 = service.mark_ready(brief2["brief_id"])
    previous = store.get_campaign_brief(
        brief1["brief_id"]
    )

    require(
        ready2["version"] == 3
        and ready2["status"] == "READY"
        and previous["status"] == "SUPERSEDED",
        "PHASE2C_BRIEF_VERSION_SUPERSEDE_PASS",
    )

    latest = service.get_latest_ready(
        campaign["campaign_id"]
    )
    require(
        latest["brief_id"] == "BRIEF_PHASE2C_002",
        "PHASE2C_LATEST_READY_PASS",
    )

    verification_blocked = False
    try:
        service.create_brief(
            campaign["campaign_id"],
            {
                "brief_id": "BRIEF_PHASE2C_UNSAFE",
                "objective": "Unsafe",
                "target_audience": {"segment": "test"},
                "key_message": "unsafe",
                "channels": ["BLOG"],
                "verification_required": False,
            },
        )
    except ValueError as exc:
        verification_blocked = (
            str(exc)
            == "CAMPAIGN_BRIEF_VERIFICATION_REQUIRED"
        )
    require(
        verification_blocked,
        "PHASE2C_VERIFICATION_POLICY_PASS",
    )

    other_campaign = store.create_campaign({
        "campaign_id": "CAMPAIGN_PHASE2C_OTHER",
        "title": "Other",
        "objective": "Other",
    })
    other_task = store.create_campaign_task({
        "task_id": "TASK_PHASE2C_OTHER",
        "campaign_id": other_campaign["campaign_id"],
        "title": "Other task",
        "assigned_agent_id": "01",
    })

    cross_blocked = False
    try:
        service.create_brief(
            campaign["campaign_id"],
            {
                "brief_id": "BRIEF_PHASE2C_CROSS",
                "objective": "Cross",
                "target_audience": {"segment": "test"},
                "key_message": "Cross",
                "channels": ["BLOG"],
                "source_task_id": other_task["task_id"],
            },
        )
    except ValueError as exc:
        cross_blocked = (
            str(exc)
            == "BRIEF_SOURCE_TASK_CAMPAIGN_MISMATCH"
        )
    require(
        cross_blocked,
        "PHASE2C_SOURCE_TASK_SCOPE_PASS",
    )

    metrics = store.get_persistence_metrics()
    require(
        "campaign_briefs" in metrics["counts"]
        and metrics["counts"]["campaign_briefs"] >= 3,
        "PHASE2C_PERSISTENCE_METRICS_PASS",
    )

    # API checks use the existing Flask app but replace its global store.
    import api as api_module
    original_store = api_module.memory_store
    try:
        api_module.memory_store = store
        client = api_module.app.test_client()

        response = client.get(
            "/api/campaigns/CAMPAIGN_PHASE2C_TEST/briefs"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["count"] >= 3,
            "PHASE2C_BRIEF_API_LIST_PASS",
        )

        response = client.get(
            "/api/campaigns/CAMPAIGN_PHASE2C_TEST/briefs/latest?status=READY"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["brief"]["brief_id"]
                == "BRIEF_PHASE2C_002",
            "PHASE2C_BRIEF_API_LATEST_PASS",
        )
    finally:
        api_module.memory_store = original_store

    print("PHASE2C_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase2c_test.db"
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
            "PHASE2C_WINDOWS_DB_CLEANUP_PASS",
        )

    print("PHASE2C_CAMPAIGN_BRIEF_SYSTEM_PASS = True")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        run_worker(Path(sys.argv[2]))
    else:
        run_parent()
