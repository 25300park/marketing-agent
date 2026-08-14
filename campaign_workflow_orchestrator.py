# -*- coding: utf-8 -*-
"""
Phase 2-B
Campaign Agent Workflow Orchestrator

This module coordinates campaign tasks without weakening any Phase 1
approval/publisher controls. Agent execution is injected so tests can use
deterministic fake executors and production can use GeminiAgentBridge.
"""

from __future__ import annotations

from datetime import datetime, timezone


VALID_AGENT_IDS = {
    "01", "02", "03", "04", "05",
    "06", "07", "08", "09", "10",
}

PRIORITY_ORDER = {
    "CRITICAL": 0,
    "HIGH": 1,
    "NORMAL": 2,
    "LOW": 3,
}


class CampaignWorkflowOrchestrator:
    def __init__(self, store, agent_executor):
        self.store = store
        self.agent_executor = agent_executor

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def _campaign_or_raise(self, campaign_id):
        campaign = self.store.get_campaign(campaign_id)
        if campaign is None:
            raise ValueError("CAMPAIGN_NOT_FOUND")
        return campaign

    def _task_map(self, campaign_id):
        tasks = self.store.list_campaign_tasks(campaign_id)
        return {
            item["task_id"]: item
            for item in tasks
        }

    def _dependency_states(self, task, task_map):
        states = []
        for dependency_id in task.get("depends_on", []):
            dependency = task_map.get(dependency_id)
            if dependency is None:
                raise ValueError("TASK_DEPENDENCY_NOT_FOUND")
            states.append(
                {
                    "task_id": dependency_id,
                    "status": dependency.get("status"),
                }
            )
        return states

    def refresh_campaign(self, campaign_id):
        campaign = self._campaign_or_raise(campaign_id)
        tasks = self.store.list_campaign_tasks(campaign_id)

        if campaign.get("status") in {
            "COMPLETED",
            "CANCELLED",
        }:
            return self.get_snapshot(campaign_id)

        task_map = {
            item["task_id"]: item
            for item in tasks
        }

        changed = []

        for task in tasks:
            if task.get("status") != "TODO":
                continue

            dependency_states = self._dependency_states(
                task,
                task_map,
            )

            if any(
                item["status"] in {
                    "BLOCKED",
                    "CANCELLED",
                }
                for item in dependency_states
            ):
                blocked = self.store.update_campaign_task_status(
                    task["task_id"],
                    "BLOCKED",
                    output={
                        "workflow_reason":
                            "DEPENDENCY_NOT_COMPLETABLE",
                        "dependencies":
                            dependency_states,
                        "updated_at":
                            self._now(),
                    },
                )
                changed.append(blocked["task_id"])
                continue

            if all(
                item["status"] == "DONE"
                for item in dependency_states
            ):
                ready = self.store.update_campaign_task_status(
                    task["task_id"],
                    "READY",
                )
                changed.append(ready["task_id"])

        snapshot = self.get_snapshot(campaign_id)
        snapshot["changed_task_ids"] = changed
        return snapshot

    def start_campaign(self, campaign_id):
        campaign = self._campaign_or_raise(campaign_id)

        if campaign.get("status") == "CANCELLED":
            raise ValueError("CAMPAIGN_CANCELLED")

        if campaign.get("status") == "COMPLETED":
            return self.get_snapshot(campaign_id)

        tasks = self.store.list_campaign_tasks(campaign_id)
        if not tasks:
            raise ValueError("CAMPAIGN_HAS_NO_TASKS")

        self.store.update_campaign_status(
            campaign_id,
            "ACTIVE",
        )

        return self.refresh_campaign(campaign_id)

    def get_snapshot(self, campaign_id):
        campaign = self._campaign_or_raise(campaign_id)
        tasks = self.store.list_campaign_tasks(campaign_id)

        counts = {}
        for task in tasks:
            status = task.get("status", "UNKNOWN")
            counts[status] = counts.get(status, 0) + 1

        runnable = [
            task["task_id"]
            for task in tasks
            if task.get("status") == "READY"
        ]

        if tasks and all(
            task.get("status") == "DONE"
            for task in tasks
        ):
            workflow_state = "COMPLETED"
        elif any(
            task.get("status") == "IN_PROGRESS"
            for task in tasks
        ):
            workflow_state = "RUNNING"
        elif runnable:
            workflow_state = "READY"
        elif any(
            task.get("status") == "BLOCKED"
            for task in tasks
        ):
            workflow_state = "BLOCKED"
        else:
            workflow_state = "WAITING"

        return {
            "campaign":
                campaign,
            "workflow_state":
                workflow_state,
            "task_count":
                len(tasks),
            "status_counts":
                counts,
            "runnable_task_ids":
                runnable,
            "tasks":
                tasks,
        }

    def _select_next_ready_task(self, campaign_id):
        tasks = self.store.list_campaign_tasks(campaign_id)

        ready = [
            task
            for task in tasks
            if task.get("status") == "READY"
        ]

        if not ready:
            return None

        ready.sort(
            key=lambda task: (
                PRIORITY_ORDER.get(
                    task.get("priority", "NORMAL"),
                    PRIORITY_ORDER["NORMAL"],
                ),
                str(task.get("created_at", "")),
                str(task.get("task_id", "")),
            )
        )

        return ready[0]

    def _build_agent_prompt(self, campaign, task, task_map):
        dependencies = []

        for dependency_id in task.get("depends_on", []):
            dependency = task_map.get(dependency_id)
            if dependency is None:
                continue
            dependencies.append(
                {
                    "task_id":
                        dependency_id,
                    "title":
                        dependency.get("title"),
                    "output":
                        dependency.get("output", {}),
                }
            )

        return (
            "=== [MRHOMES Campaign Workflow Task] ===\n"
            f"Campaign ID: {campaign.get('campaign_id')}\n"
            f"Campaign Title: {campaign.get('title')}\n"
            f"Campaign Objective: {campaign.get('objective')}\n"
            f"Task ID: {task.get('task_id')}\n"
            f"Task Title: {task.get('title')}\n"
            f"Task Description: {task.get('description')}\n"
            f"Task Input: {task.get('input', {})}\n"
            f"Dependency Outputs: {dependencies}\n\n"
            "Complete only this assigned task. "
            "Do not invent unverified market facts. "
            "Return a work result that can be handed to the next agent."
        )

    def run_next(self, campaign_id):
        campaign = self._campaign_or_raise(campaign_id)

        if campaign.get("status") != "ACTIVE":
            raise ValueError("CAMPAIGN_NOT_ACTIVE")

        self.refresh_campaign(campaign_id)

        task = self._select_next_ready_task(campaign_id)

        if task is None:
            snapshot = self.get_snapshot(campaign_id)
            if (
                snapshot["task_count"] > 0
                and
                snapshot["status_counts"].get(
                    "DONE",
                    0,
                )
                == snapshot["task_count"]
            ):
                self.store.update_campaign_status(
                    campaign_id,
                    "COMPLETED",
                )
                snapshot = self.get_snapshot(
                    campaign_id
                )

            return {
                "ok": True,
                "executed": False,
                "reason": "NO_READY_TASK",
                "snapshot": snapshot,
            }

        agent_id = str(
            task.get(
                "assigned_agent_id",
                "",
            )
        ).strip()

        if not agent_id:
            blocked = self.store.update_campaign_task_status(
                task["task_id"],
                "BLOCKED",
                output={
                    "workflow_reason":
                        "TASK_AGENT_REQUIRED",
                    "updated_at":
                        self._now(),
                },
            )
            return {
                "ok": False,
                "executed": False,
                "reason": "TASK_AGENT_REQUIRED",
                "task": blocked,
                "snapshot":
                    self.get_snapshot(
                        campaign_id
                    ),
            }

        if agent_id not in VALID_AGENT_IDS:
            blocked = self.store.update_campaign_task_status(
                task["task_id"],
                "BLOCKED",
                output={
                    "workflow_reason":
                        "TASK_AGENT_INVALID",
                    "agent_id":
                        agent_id,
                    "updated_at":
                        self._now(),
                },
            )
            return {
                "ok": False,
                "executed": False,
                "reason": "TASK_AGENT_INVALID",
                "task": blocked,
                "snapshot":
                    self.get_snapshot(
                        campaign_id
                    ),
            }

        task_map = self._task_map(campaign_id)
        prompt = self._build_agent_prompt(
            campaign,
            task,
            task_map,
        )

        self.store.update_campaign_task_status(
            task["task_id"],
            "IN_PROGRESS",
        )

        try:
            response = self.agent_executor(
                agent_id,
                prompt,
            )

            if response is None:
                raise RuntimeError(
                    "AGENT_EXECUTION_EMPTY_RESPONSE"
                )

            completed = (
                self.store
                .update_campaign_task_status(
                    task["task_id"],
                    "DONE",
                    output={
                        "agent_id":
                            agent_id,
                        "response":
                            str(response),
                        "executed_at":
                            self._now(),
                    },
                )
            )

        except Exception as exc:
            blocked = (
                self.store
                .update_campaign_task_status(
                    task["task_id"],
                    "BLOCKED",
                    output={
                        "workflow_reason":
                            "AGENT_EXECUTION_FAILED",
                        "agent_id":
                            agent_id,
                        "error":
                            str(exc),
                        "failed_at":
                            self._now(),
                    },
                )
            )

            return {
                "ok": False,
                "executed": True,
                "reason":
                    "AGENT_EXECUTION_FAILED",
                "task":
                    blocked,
                "snapshot":
                    self.get_snapshot(
                        campaign_id
                    ),
            }

        snapshot = self.refresh_campaign(
            campaign_id
        )

        if (
            snapshot["task_count"] > 0
            and
            snapshot["status_counts"].get(
                "DONE",
                0,
            )
            == snapshot["task_count"]
        ):
            self.store.update_campaign_status(
                campaign_id,
                "COMPLETED",
            )
            snapshot = self.get_snapshot(
                campaign_id
            )

        return {
            "ok": True,
            "executed": True,
            "task": completed,
            "snapshot": snapshot,
        }

    def run_until_wait(self, campaign_id, max_steps=20):
        max_steps = max(
            1,
            min(
                int(max_steps),
                100,
            ),
        )

        executions = []

        for _ in range(max_steps):
            result = self.run_next(
                campaign_id
            )
            executions.append(result)

            if not result.get("executed"):
                break

            if not result.get("ok"):
                break

            if (
                result.get(
                    "snapshot",
                    {}
                ).get(
                    "workflow_state"
                )
                == "COMPLETED"
            ):
                break

        return {
            "ok": all(
                item.get("ok")
                for item in executions
            ),
            "execution_count":
                sum(
                    1
                    for item in executions
                    if item.get("executed")
                ),
            "executions":
                executions,
            "snapshot":
                self.get_snapshot(
                    campaign_id
                ),
        }
