from __future__ import annotations

import copy
from typing import Any, Dict

from channel_content_adapter_service import ChannelContentAdapterService


class ChannelContentWorkflowBridgeService:
    """
    Read-only bridge from the existing canonical content workflow/version store
    into OPS-002 channel-specific derived payloads.

    Authority boundaries:
    - does not mutate content workflow state
    - does not create/modify QA or CEO approvals
    - does not create publisher jobs
    - does not perform provider writes
    """

    def __init__(self, store, adapter=None):
        self.store = store
        self.adapter = adapter or ChannelContentAdapterService()

    def _workflow(self, content_id: str) -> Dict[str, Any]:
        workflow = self.store.get_content_workflow(content_id)
        if not workflow:
            raise ValueError("CONTENT_WORKFLOW_NOT_FOUND")
        return copy.deepcopy(workflow)

    def _latest_content(self, content_id: str) -> Dict[str, Any]:
        content = self.store.get_content_object(content_id)
        if not content:
            raise ValueError("CONTENT_VERSION_NOT_READY")

        body = str(content.get("content_body") or "").strip()
        if not body:
            raise ValueError("CONTENT_BODY_NOT_READY")

        return copy.deepcopy(content)

    @staticmethod
    def _metadata(workflow: Dict[str, Any]) -> Dict[str, Any]:
        value = workflow.get("metadata")
        return copy.deepcopy(value) if isinstance(value, dict) else {}

    def build_master_content(
        self,
        content_id: str,
        *,
        overrides: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        workflow = self._workflow(content_id)
        content = self._latest_content(content_id)
        metadata = self._metadata(workflow)
        overrides = copy.deepcopy(overrides or {})

        stored_version = content.get("content_version")
        workflow_version = workflow.get("current_version")

        if workflow_version not in (None, "", 0, "0") and stored_version not in (
            None,
            "",
        ):
            if str(workflow_version) != str(stored_version):
                raise ValueError("CONTENT_VERSION_BINDING_MISMATCH")

        master = {
            "content_id": str(content_id),
            "version": str(stored_version or workflow_version or "v1"),
            "title": str(
                overrides.get("title")
                or workflow.get("title")
                or metadata.get("title")
                or ""
            ).strip(),
            "body": str(content.get("content_body") or "").strip(),
            "cta": str(
                overrides.get("cta")
                or overrides.get("call_to_action")
                or metadata.get("cta")
                or metadata.get("call_to_action")
                or ""
            ).strip(),
            "url": str(
                overrides.get("url")
                or overrides.get("link")
                or metadata.get("url")
                or metadata.get("link")
                or ""
            ).strip(),
            "hashtags": copy.deepcopy(
                overrides.get("hashtags")
                if "hashtags" in overrides
                else metadata.get("hashtags", [])
            ),
            "assets": copy.deepcopy(
                overrides.get("assets")
                if "assets" in overrides
                else metadata.get("assets", [])
            ),
            "source_channel": str(workflow.get("channel") or "").upper(),
            "content_hash": str(content.get("content_hash") or ""),
        }
        return master

    def adapt(
        self,
        content_id: str,
        channel: str,
        *,
        overrides: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        master = self.build_master_content(content_id, overrides=overrides)
        result = self.adapter.adapt(master, channel)
        result["workflow_binding"] = {
            "content_id": master["content_id"],
            "content_version": master["version"],
            "content_hash": master["content_hash"],
            "source_channel": master["source_channel"],
        }
        result["governance"]["workflow_mutated"] = False
        result["governance"]["approval_mutated"] = False
        result["governance"]["publisher_job_created"] = False
        return result

    def adapt_all(
        self,
        content_id: str,
        *,
        overrides: Dict[str, Any] | None = None,
    ) -> Dict[str, Dict[str, Any]]:
        master = self.build_master_content(content_id, overrides=overrides)
        results = self.adapter.adapt_all(master)
        for item in results.values():
            item["workflow_binding"] = {
                "content_id": master["content_id"],
                "content_version": master["version"],
                "content_hash": master["content_hash"],
                "source_channel": master["source_channel"],
            }
            item["governance"]["workflow_mutated"] = False
            item["governance"]["approval_mutated"] = False
            item["governance"]["publisher_job_created"] = False
        return results
