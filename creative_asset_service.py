# -*- coding: utf-8 -*-
"""
Phase 2-E — Creative Brief / Asset Model

Creates a canonical creative brief from REVIEW_READY content and registers
asset requests. No external image generation, upload, or publishing is
performed in this phase.
"""

from __future__ import annotations


class CreativeAssetService:
    def __init__(self, store):
        self.store = store

    def create_creative_brief(
        self,
        content_id,
        payload,
    ):
        workflow = self.store.get_content_workflow(
            content_id
        )
        if workflow is None:
            raise ValueError("CONTENT_WORKFLOW_NOT_FOUND")
        if workflow.get("workflow_status") != "REVIEW_READY":
            raise ValueError(
                "CREATIVE_BRIEF_REQUIRES_REVIEW_READY_CONTENT"
            )

        content_version = int(
            workflow.get("current_version", 0) or 0
        )
        if content_version < 1:
            raise ValueError(
                "CREATIVE_BRIEF_CONTENT_VERSION_REQUIRED"
            )

        brief_id = str(
            payload.get("creative_brief_id", "")
        ).strip()
        if not brief_id:
            raise ValueError("CREATIVE_BRIEF_ID_REQUIRED")

        return self.store.create_creative_brief({
            "creative_brief_id": brief_id,
            "content_id": content_id,
            "source_content_version": content_version,
            "status": "DRAFT",
            "visual_direction": payload.get(
                "visual_direction",
                {},
            ),
            "required_assets": payload.get(
                "required_assets",
                [],
            ),
            "brand_rules": payload.get(
                "brand_rules",
                {},
            ),
            "dimensions": payload.get(
                "dimensions",
                {},
            ),
            "prompt_guidance": payload.get(
                "prompt_guidance",
                "",
            ),
            "created_by_agent_id": payload.get(
                "created_by_agent_id",
                "07",
            ),
        })

    def mark_ready(self, creative_brief_id):
        return self.store.mark_creative_brief_ready(
            creative_brief_id
        )

    def provision_asset_requests(
        self,
        creative_brief_id,
        payload=None,
    ):
        payload = payload or {}
        brief = self.store.get_creative_brief(
            creative_brief_id
        )
        if brief is None:
            raise ValueError("CREATIVE_BRIEF_NOT_FOUND")
        if brief.get("status") != "READY":
            raise ValueError(
                "ASSET_REQUIRES_READY_CREATIVE_BRIEF"
            )

        definitions = payload.get(
            "assets",
            brief.get("required_assets", []),
        )
        if not isinstance(definitions, list) or not definitions:
            raise ValueError("ASSET_REQUESTS_REQUIRED")

        created = []
        for index, definition in enumerate(
            definitions,
            start=1,
        ):
            if not isinstance(definition, dict):
                raise ValueError(
                    "ASSET_REQUEST_DEFINITION_INVALID"
                )

            asset_id = str(
                definition.get("asset_id", "")
            ).strip()
            if not asset_id:
                asset_id = (
                    f"{creative_brief_id}:ASSET:{index:02d}"
                )

            existing = self.store.get_marketing_asset(
                asset_id
            )
            if existing is not None:
                if (
                    existing.get("creative_brief_id")
                    != creative_brief_id
                ):
                    raise ValueError(
                        "ASSET_ID_ALREADY_EXISTS"
                    )
                created.append(existing)
                continue

            created.append(
                self.store.create_marketing_asset({
                    "asset_id": asset_id,
                    "creative_brief_id":
                        creative_brief_id,
                    "asset_type":
                        definition.get(
                            "asset_type",
                            "IMAGE",
                        ),
                    "asset_role":
                        definition.get(
                            "asset_role",
                            "",
                        ),
                    "version":
                        definition.get(
                            "version",
                            1,
                        ),
                    "provider":
                        definition.get(
                            "provider",
                            "",
                        ),
                    "width":
                        definition.get("width"),
                    "height":
                        definition.get("height"),
                    "mime_type":
                        definition.get(
                            "mime_type",
                            "",
                        ),
                    "metadata":
                        definition.get(
                            "metadata",
                            {},
                        ),
                })
            )

        return {
            "creative_brief": brief,
            "asset_count": len(created),
            "assets": created,
        }

    def get_snapshot(self, creative_brief_id):
        brief = self.store.get_creative_brief(
            creative_brief_id
        )
        if brief is None:
            raise ValueError("CREATIVE_BRIEF_NOT_FOUND")

        return {
            "creative_brief": brief,
            "content_workflow":
                self.store.get_content_workflow(
                    brief["content_id"]
                ),
            "content":
                self.store.get_content_object(
                    brief["content_id"],
                    brief["source_content_version"],
                ),
            "assets":
                self.store.list_marketing_assets(
                    creative_brief_id=
                        creative_brief_id
                ),
        }
