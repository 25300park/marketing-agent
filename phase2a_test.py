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

    store = MemoryStore(db_path)

    campaign = store.create_campaign({
        "campaign_id": "CAMPAIGN_PHASE2A_TEST",
        "title": "BGC Rental Campaign",
        "objective": "Generate qualified rental leads",
        "status": "DRAFT",
        "priority": "HIGH",
        "owner_agent_id": "01",
        "created_by": "CEO",
        "metadata": {"channel_scope": ["BLOG", "FB", "IG"]},
    })
    require(
        campaign["campaign_id"] == "CAMPAIGN_PHASE2A_TEST"
        and campaign["status"] == "DRAFT"
        and campaign["priority"] == "HIGH",
        "PHASE2A_CAMPAIGN_CREATE_PASS",
    )

    first_task = store.create_campaign_task({
        "task_id": "TASK_PHASE2A_001",
        "campaign_id": campaign["campaign_id"],
        "title": "Prepare campaign brief",
        "assigned_agent_id": "01",
        "status": "READY",
        "input": {"instruction": "Promote verified BGC rentals"},
    })
    second_task = store.create_campaign_task({
        "task_id": "TASK_PHASE2A_002",
        "campaign_id": campaign["campaign_id"],
        "title": "Prepare content strategy",
        "assigned_agent_id": "02",
        "depends_on": [first_task["task_id"]],
    })
    require(
        second_task["depends_on"] == ["TASK_PHASE2A_001"],
        "PHASE2A_TASK_DEPENDENCY_PASS",
    )

    tasks = store.list_campaign_tasks(campaign["campaign_id"])
    require(len(tasks) == 2, "PHASE2A_TASK_LIST_PASS")

    completed = store.update_campaign_task_status(
        first_task["task_id"],
        "DONE",
        output={"brief_id": "BRIEF_PHASE2A_001"},
    )
    require(
        completed["status"] == "DONE"
        and completed["output"]["brief_id"] == "BRIEF_PHASE2A_001",
        "PHASE2A_TASK_STATUS_PASS",
    )

    active = store.update_campaign_status(
        campaign["campaign_id"], "ACTIVE"
    )
    require(
        active["status"] == "ACTIVE",
        "PHASE2A_CAMPAIGN_STATUS_PASS",
    )

    blocked = False
    try:
        store.create_campaign_task({
            "task_id": "TASK_PHASE2A_SELF",
            "campaign_id": campaign["campaign_id"],
            "title": "Invalid self dependency",
            "depends_on": ["TASK_PHASE2A_SELF"],
        })
    except ValueError as exc:
        blocked = str(exc) == "TASK_SELF_DEPENDENCY_BLOCKED"
    require(blocked, "PHASE2A_SELF_DEPENDENCY_BLOCK_PASS")

    import api as api_module

    original_store = api_module.memory_store
    try:
        api_module.memory_store = store
        client = api_module.app.test_client()

        response = client.get("/api/campaigns")
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["count"] == 1,
            "PHASE2A_CAMPAIGN_API_LIST_PASS",
        )

        response = client.get(
            "/api/campaigns/CAMPAIGN_PHASE2A_TEST/tasks"
        )
        body = response.get_json()
        require(
            response.status_code == 200
            and body["ok"] is True
            and body["count"] == 2,
            "PHASE2A_TASK_API_LIST_PASS",
        )
    finally:
        api_module.memory_store = original_store

    print("PHASE2A_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase2a_test.db"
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
            "PHASE2A_WINDOWS_DB_CLEANUP_PASS",
        )

    print("PHASE2A_CAMPAIGN_TASK_MODEL_PASS = True")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        run_worker(Path(sys.argv[2]))
    else:
        run_parent()
