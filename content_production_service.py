# -*- coding: utf-8 -*-
"""
Phase 2-D — Content Production Workflow

READY Campaign Brief
    -> Agent 05 content planning task
    -> Agent 06 copy task
    -> Agent 07 designer handoff task
    -> REVIEW_READY content workflow

The existing Phase 1 canonical content_objects table remains the immutable
content-version store. This service only adds campaign workflow metadata.
"""

from __future__ import annotations

import hashlib


class ContentProductionService:
    def __init__(self, store):
        self.store = store

    @staticmethod
    def _task_ids(content_id):
        base = str(content_id).strip()
        return {
            "planner": f"{base}:PLAN",
            "copy": f"{base}:COPY",
            "designer": f"{base}:DESIGN",
        }

    def provision_from_ready_brief(
        self,
        campaign_id,
        brief_id,
        payload,
    ):
        campaign = self.store.get_campaign(campaign_id)
        if campaign is None:
            raise ValueError("CAMPAIGN_NOT_FOUND")

        brief = self.store.get_campaign_brief(brief_id)
        if brief is None:
            raise ValueError("CAMPAIGN_BRIEF_NOT_FOUND")
        if brief.get("campaign_id") != campaign_id:
            raise ValueError(
                "CONTENT_BRIEF_CAMPAIGN_MISMATCH"
            )
        if brief.get("status") != "READY":
            raise ValueError(
                "CONTENT_REQUIRES_READY_BRIEF"
            )

        content_id = str(
            payload.get("content_id", "")
        ).strip()
        title = str(payload.get("title", "")).strip()
        channel = str(payload.get("channel", "")).strip().upper()

        if not content_id:
            raise ValueError("CONTENT_ID_REQUIRED")
        if not title:
            raise ValueError("CONTENT_TITLE_REQUIRED")
        if not channel:
            raise ValueError("CONTENT_CHANNEL_REQUIRED")

        if self.store.get_content_workflow(content_id):
            raise ValueError(
                "CONTENT_WORKFLOW_ID_ALREADY_EXISTS"
            )

        task_ids = self._task_ids(content_id)

        brief_context = {
            "brief_id": brief.get("brief_id"),
            "brief_version": brief.get("version"),
            "objective": brief.get("objective"),
            "target_audience": brief.get("target_audience"),
            "key_message": brief.get("key_message"),
            "channels": brief.get("channels"),
            "call_to_action": brief.get("call_to_action"),
            "constraints": brief.get("constraints"),
            "success_metrics": brief.get("success_metrics"),
            "verification_required":
                brief.get("verification_required"),
        }

        planner = self.store.create_campaign_task({
            "task_id": task_ids["planner"],
            "campaign_id": campaign_id,
            "title": f"Content Plan: {title}",
            "description":
                "Create a structured content plan from the READY campaign brief.",
            "assigned_agent_id": "05",
            "status": "TODO",
            "priority": payload.get("priority", "NORMAL"),
            "input": {
                "content_id": content_id,
                "role": "CONTENT_PLANNER",
                "brief": brief_context,
                "channel": channel,
            },
        })

        copy = self.store.create_campaign_task({
            "task_id": task_ids["copy"],
            "campaign_id": campaign_id,
            "title": f"Copy Draft: {title}",
            "description":
                "Write channel-ready copy using the approved brief and planner output.",
            "assigned_agent_id": "06",
            "status": "TODO",
            "priority": payload.get("priority", "NORMAL"),
            "depends_on": [planner["task_id"]],
            "input": {
                "content_id": content_id,
                "role": "COPYWRITER",
                "brief_id": brief_id,
                "channel": channel,
            },
        })

        designer = self.store.create_campaign_task({
            "task_id": task_ids["designer"],
            "campaign_id": campaign_id,
            "title": f"Designer Handoff: {title}",
            "description":
                "Prepare a creative handoff from the final copy. No image generation yet.",
            "assigned_agent_id": "07",
            "status": "TODO",
            "priority": payload.get("priority", "NORMAL"),
            "depends_on": [copy["task_id"]],
            "input": {
                "content_id": content_id,
                "role": "GRAPHIC_DESIGNER",
                "brief_id": brief_id,
                "channel": channel,
            },
        })

        workflow = self.store.create_content_workflow({
            "content_id": content_id,
            "campaign_id": campaign_id,
            "brief_id": brief_id,
            "title": title,
            "content_type": payload.get(
                "content_type",
                "POST",
            ),
            "channel": channel,
            "workflow_status": "PLANNED",
            "planner_task_id": planner["task_id"],
            "copy_task_id": copy["task_id"],
            "designer_task_id": designer["task_id"],
            "metadata": payload.get("metadata", {}),
        })

        return {
            "workflow": workflow,
            "tasks": {
                "planner": planner,
                "copy": copy,
                "designer": designer,
            },
        }

    def sync_from_tasks(self, content_id):
        workflow = self.store.get_content_workflow(
            content_id
        )
        if workflow is None:
            raise ValueError("CONTENT_WORKFLOW_NOT_FOUND")

        planner = self.store.get_campaign_task(
            workflow["planner_task_id"]
        )
        copy = self.store.get_campaign_task(
            workflow["copy_task_id"]
        )
        designer = self.store.get_campaign_task(
            workflow["designer_task_id"]
        )

        if any(
            task is None
            for task in (planner, copy, designer)
        ):
            raise ValueError(
                "CONTENT_WORKFLOW_TASK_NOT_FOUND"
            )

        if any(
            task.get("status") in {
                "BLOCKED",
                "CANCELLED",
            }
            for task in (planner, copy, designer)
        ):
            return self.store.update_content_workflow(
                content_id,
                workflow_status="BLOCKED",
            )

        plan = workflow.get("plan", {})
        if planner.get("status") == "DONE":
            plan = {
                "agent_id": "05",
                "task_id": planner["task_id"],
                "output": planner.get("output", {}),
            }

        current_version = int(
            workflow.get("current_version", 0)
        )

        if copy.get("status") == "DONE":
            response = str(
                copy.get("output", {}).get(
                    "response",
                    "",
                )
            ).strip()
            if not response:
                raise ValueError(
                    "CONTENT_COPY_OUTPUT_REQUIRED"
                )

            latest = self.store.get_content_object(
                content_id
            )
            latest_body = (
                str(latest.get("content_body", ""))
                if latest
                else None
            )

            if latest_body != response:
                next_version = (
                    self.store.get_next_content_version(
                        content_id
                    )
                )
                content_hash = hashlib.sha256(
                    response.encode("utf-8")
                ).hexdigest()

                self.store.add_content_version_as_current(
                    {
                        "content_id": content_id,
                        "content_version": next_version,
                        "content_body": response,
                        "content_hash": content_hash,
                        "hash_algorithm": "SHA-256",
                        "created_by": "06",
                    },
                    base_version=(
                        latest.get("content_version")
                        if latest
                        else None
                    ),
                )
                current_version = next_version
            elif latest:
                current_version = int(
                    latest["content_version"]
                )

        designer_handoff = workflow.get(
            "designer_handoff",
            {},
        )
        status = "PRODUCING"

        if current_version > 0:
            status = "DRAFT"

        if designer.get("status") == "DONE":
            if current_version <= 0:
                raise ValueError(
                    "CONTENT_DRAFT_REQUIRED_BEFORE_REVIEW"
                )

            designer_handoff = {
                "agent_id": "07",
                "task_id": designer["task_id"],
                "output": designer.get("output", {}),
                "content_version": current_version,
            }
            status = "REVIEW_READY"

            self.store.update_content_status(
                content_id,
                current_version,
                "REVIEW_READY",
            )

        return self.store.update_content_workflow(
            content_id,
            workflow_status=status,
            current_version=current_version,
            plan=plan,
            designer_handoff=designer_handoff,
        )

    def get_snapshot(self, content_id):
        workflow = self.store.get_content_workflow(
            content_id
        )
        if workflow is None:
            raise ValueError("CONTENT_WORKFLOW_NOT_FOUND")

        content = None
        if workflow["current_version"] > 0:
            content = self.store.get_content_object(
                content_id,
                workflow["current_version"],
            )

        return {
            "workflow": workflow,
            "content": content,
            "tasks": {
                "planner": self.store.get_campaign_task(
                    workflow["planner_task_id"]
                ),
                "copy": self.store.get_campaign_task(
                    workflow["copy_task_id"]
                ),
                "designer": self.store.get_campaign_task(
                    workflow["designer_task_id"]
                ),
            },
        }
