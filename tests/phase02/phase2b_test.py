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
    return (
        f"FAKE_AGENT_RESPONSE:{agent_id}:"
        + prompt.splitlines()[0]
    )


def run_worker(db_path):
    from memory_store import MemoryStore
    from campaign_workflow_orchestrator import (
        CampaignWorkflowOrchestrator,
    )

    store = MemoryStore(db_path)

    campaign = store.create_campaign({
        "campaign_id": "CAMPAIGN_PHASE2B_TEST",
        "title": "Phase 2-B Workflow",
        "objective": "Validate agent task orchestration",
        "status": "DRAFT",
        "priority": "HIGH",
        "owner_agent_id": "01",
        "created_by": "CEO",
    })

    store.create_campaign_task({
        "task_id": "TASK_PHASE2B_001",
        "campaign_id": campaign["campaign_id"],
        "title": "CMO campaign interpretation",
        "assigned_agent_id": "01",
        "status": "TODO",
        "priority": "HIGH",
        "input": {"instruction": "Create campaign direction"},
    })

    store.create_campaign_task({
        "task_id": "TASK_PHASE2B_002",
        "campaign_id": campaign["campaign_id"],
        "title": "Content strategy",
        "assigned_agent_id": "02",
        "status": "TODO",
        "depends_on": ["TASK_PHASE2B_001"],
    })

    orchestrator = CampaignWorkflowOrchestrator(
        store,
        fake_executor,
    )

    started = orchestrator.start_campaign(
        campaign["campaign_id"]
    )
    require(
        started["campaign"]["status"] == "ACTIVE"
        and started["workflow_state"] == "READY"
        and started["runnable_task_ids"]
            == ["TASK_PHASE2B_001"],
        "PHASE2B_WORKFLOW_START_PASS",
    )

    first = orchestrator.run_next(
        campaign["campaign_id"]
    )
    task1 = store.get_campaign_task(
        "TASK_PHASE2B_001"
    )
    task2 = store.get_campaign_task(
        "TASK_PHASE2B_002"
    )

    require(
        first["ok"] is True
        and first["executed"] is True
        and task1["status"] == "DONE"
        and task2["status"] == "READY",
        "PHASE2B_DEPENDENCY_PROMOTION_PASS",
    )

    require(
        task1["output"]["agent_id"] == "01"
        and "FAKE_AGENT_RESPONSE:01"
            in task1["output"]["response"],
        "PHASE2B_AGENT_OUTPUT_HANDOFF_PASS",
    )

    second = orchestrator.run_next(
        campaign["campaign_id"]
    )
    final_snapshot = second["snapshot"]

    require(
        second["ok"] is True
        and final_snapshot["workflow_state"]
            == "COMPLETED"
        and final_snapshot["campaign"]["status"]
            == "COMPLETED",
        "PHASE2B_CAMPAIGN_COMPLETION_PASS",
    )

    fail_campaign = store.create_campaign({
        "campaign_id": "CAMPAIGN_PHASE2B_FAIL",
        "title": "Failure Workflow",
        "objective": "Validate fail-closed execution",
        "status": "DRAFT",
        "priority": "NORMAL",
        "owner_agent_id": "01",
        "created_by": "TEST",
    })

    store.create_campaign_task({
        "task_id": "TASK_PHASE2B_FAIL_001",
        "campaign_id": fail_campaign["campaign_id"],
        "title": "Invalid assignment",
        "assigned_agent_id": "99",
        "status": "TODO",
    })

    orchestrator.start_campaign(
        fail_campaign["campaign_id"]
    )

    failed = orchestrator.run_next(
        fail_campaign["campaign_id"]
    )

    require(
        failed["ok"] is False
        and failed["reason"] == "TASK_AGENT_INVALID"
        and failed["task"]["status"] == "BLOCKED",
        "PHASE2B_INVALID_AGENT_FAIL_CLOSED_PASS",
    )

    dep_campaign = store.create_campaign({
        "campaign_id": "CAMPAIGN_PHASE2B_DEP_FAIL",
        "title": "Dependency Failure Workflow",
        "objective": "Validate dependency blocking",
        "status": "DRAFT",
        "priority": "NORMAL",
        "owner_agent_id": "01",
        "created_by": "TEST",
    })

    store.create_campaign_task({
        "task_id": "TASK_PHASE2B_DEP_001",
        "campaign_id": dep_campaign["campaign_id"],
        "title": "Blocked predecessor",
        "assigned_agent_id": "01",
        "status": "BLOCKED",
    })

    store.create_campaign_task({
        "task_id": "TASK_PHASE2B_DEP_002",
        "campaign_id": dep_campaign["campaign_id"],
        "title": "Dependent task",
        "assigned_agent_id": "02",
        "status": "TODO",
        "depends_on": ["TASK_PHASE2B_DEP_001"],
    })

    dep_snapshot = orchestrator.start_campaign(
        dep_campaign["campaign_id"]
    )
    dependent = store.get_campaign_task(
        "TASK_PHASE2B_DEP_002"
    )

    require(
        dep_snapshot["workflow_state"] == "BLOCKED"
        and dependent["status"] == "BLOCKED"
        and dependent["output"]["workflow_reason"]
            == "DEPENDENCY_NOT_COMPLETABLE",
        "PHASE2B_DEPENDENCY_FAIL_CLOSED_PASS",
    )

    import api as api_module

    original_store = api_module.memory_store
    original_chat = api_module.bridge.chat_with_agent

    try:
        api_module.memory_store = store
        api_module.bridge.chat_with_agent = fake_executor

        api_campaign = store.create_campaign({
            "campaign_id": "CAMPAIGN_PHASE2B_API",
            "title": "API Workflow",
            "objective": "Validate workflow API",
            "status": "DRAFT",
            "priority": "NORMAL",
            "owner_agent_id": "01",
            "created_by": "TEST",
        })

        store.create_campaign_task({
            "task_id": "TASK_PHASE2B_API_001",
            "campaign_id": api_campaign["campaign_id"],
            "title": "API Agent Task",
            "assigned_agent_id": "01",
            "status": "TODO",
        })

        client = api_module.app.test_client()

        response = client.post(
            "/api/campaigns/CAMPAIGN_PHASE2B_API/workflow/start"
        )
        body = response.get_json()

        require(
            response.status_code == 200
            and body["ok"] is True
            and body["workflow"]["workflow_state"]
                == "READY",
            "PHASE2B_WORKFLOW_API_START_PASS",
        )

        response = client.post(
            "/api/campaigns/CAMPAIGN_PHASE2B_API/workflow/run-next"
        )
        body = response.get_json()

        require(
            response.status_code == 200
            and body["ok"] is True
            and body["result"]["executed"] is True
            and body["result"]["snapshot"][
                "workflow_state"
            ] == "COMPLETED",
            "PHASE2B_WORKFLOW_API_RUN_PASS",
        )

        response = client.get(
            "/api/campaigns/CAMPAIGN_PHASE2B_API/workflow"
        )
        body = response.get_json()

        require(
            response.status_code == 200
            and body["ok"] is True
            and body["workflow"]["campaign"]["status"]
                == "COMPLETED",
            "PHASE2B_WORKFLOW_API_SNAPSHOT_PASS",
        )

    finally:
        api_module.memory_store = original_store
        api_module.bridge.chat_with_agent = original_chat

    print("PHASE2B_WORKER_PASS = True")


def run_parent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "phase2b_test.db"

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
            "PHASE2B_WINDOWS_DB_CLEANUP_PASS",
        )

    print(
        "PHASE2B_AGENT_WORKFLOW_ORCHESTRATOR_PASS = True"
    )


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        run_worker(Path(sys.argv[2]))
    else:
        run_parent()
