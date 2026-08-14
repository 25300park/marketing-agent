# -*- coding: utf-8 -*-
"""
Phase 2-C Campaign Brief System.

Creates structured campaign briefs from CMO/CEO workflow output while
preserving the Phase 1 rule that market facts are not automatically verified.
"""

from __future__ import annotations


class CampaignBriefService:
    REQUIRED_READY_FIELDS = (
        "objective",
        "target_audience",
        "key_message",
        "channels",
    )

    def __init__(self, store):
        self.store = store

    def create_brief(self, campaign_id, payload):
        if not isinstance(payload, dict):
            raise ValueError("CAMPAIGN_BRIEF_PAYLOAD_INVALID")

        data = dict(payload)
        data["campaign_id"] = str(campaign_id)

        if "verification_required" not in data:
            data["verification_required"] = True

        if data.get("verification_required") is not True:
            raise ValueError(
                "CAMPAIGN_BRIEF_VERIFICATION_REQUIRED"
            )

        requested_status = str(
            data.get("status", "DRAFT")
        ).strip().upper()
        if requested_status != "DRAFT":
            raise ValueError(
                "CAMPAIGN_BRIEF_CREATE_STATUS_DRAFT_ONLY"
            )
        data["status"] = "DRAFT"

        return self.store.create_campaign_brief(data)

    def validate_ready(self, brief):
        if brief is None:
            raise ValueError("CAMPAIGN_BRIEF_NOT_FOUND")

        missing = []

        if not str(brief.get("objective", "")).strip():
            missing.append("objective")

        audience = brief.get("target_audience")
        if not isinstance(audience, dict) or not audience:
            missing.append("target_audience")

        if not str(brief.get("key_message", "")).strip():
            missing.append("key_message")

        channels = brief.get("channels")
        if not isinstance(channels, list) or not channels:
            missing.append("channels")

        if brief.get("verification_required") is not True:
            missing.append("verification_required")

        if missing:
            raise ValueError(
                "CAMPAIGN_BRIEF_NOT_READY:"
                + ",".join(missing)
            )

        return True

    def mark_ready(self, brief_id):
        brief = self.store.get_campaign_brief(brief_id)
        self.validate_ready(brief)

        campaign_id = brief["campaign_id"]
        ready_briefs = self.store.list_campaign_briefs(
            campaign_id,
            status="READY",
            limit=100,
        )

        for previous in ready_briefs:
            if previous["brief_id"] == brief_id:
                continue
            self.store.update_campaign_brief_status(
                previous["brief_id"],
                "SUPERSEDED",
            )

        return self.store.update_campaign_brief_status(
            brief_id,
            "READY",
        )

    def create_from_cmo_output(
        self,
        campaign_id,
        cmo_output,
        *,
        brief_id,
        source_task_id=None,
    ):
        if not isinstance(cmo_output, dict):
            raise ValueError("CMO_BRIEF_OUTPUT_INVALID")

        if source_task_id:
            source_task = self.store.get_campaign_task(
                source_task_id
            )
            if source_task is None:
                raise ValueError("BRIEF_SOURCE_TASK_NOT_FOUND")
            if source_task.get("campaign_id") != str(campaign_id):
                raise ValueError(
                    "BRIEF_SOURCE_TASK_CAMPAIGN_MISMATCH"
                )
            if source_task.get("status") != "DONE":
                raise ValueError("CMO_SOURCE_TASK_NOT_DONE")
            if str(
                source_task.get("assigned_agent_id", "")
            ).zfill(2) != "01":
                raise ValueError("CMO_SOURCE_TASK_AGENT_INVALID")

        payload = {
            "brief_id": brief_id,
            "title": cmo_output.get("title", ""),
            "objective": cmo_output.get("objective", ""),
            "target_audience": cmo_output.get(
                "target_audience",
                {},
            ),
            "key_message": cmo_output.get("key_message", ""),
            "channels": cmo_output.get("channels", []),
            "offer": cmo_output.get("offer", ""),
            "call_to_action": cmo_output.get(
                "call_to_action",
                "",
            ),
            "constraints": cmo_output.get("constraints", {}),
            "success_metrics": cmo_output.get(
                "success_metrics",
                {},
            ),
            "verification_required": True,
            "source_task_id": source_task_id,
            "created_by_agent_id": "01",
            "status": "DRAFT",
        }

        return self.create_brief(
            campaign_id,
            payload,
        )

    def get_latest_ready(self, campaign_id):
        return self.store.get_latest_campaign_brief(
            campaign_id,
            status="READY",
        )
