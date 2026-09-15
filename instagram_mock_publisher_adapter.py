# -*- coding: utf-8 -*-
"""Dedicated Instagram mock publisher adapter for Phase 3-F."""

from __future__ import annotations

from publisher_adapter import (
    PublisherAdapter,
)
from src.foundations.publishing_contracts import (
    EXECUTION_MODE_NO_NETWORK,
    utc_now,
)
from src.foundations.instagram_adapter_contracts import (
    validate_instagram_request,
)


class InstagramMockPublisherAdapter(
    PublisherAdapter
):
    adapter_id = "MOCK_INSTAGRAM"
    channel = "INSTAGRAM"
    execution_mode = (
        EXECUTION_MODE_NO_NETWORK
    )

    def capabilities(self):
        return {
            "adapter_id":
                self.adapter_id,
            "channel":
                self.channel,
            "execution_mode":
                self.execution_mode,
            "mock_only":
                True,
            "network_allowed":
                False,
            "media_required":
                True,
            "requires_asset_ids":
                True,
            "resource":
                "/{ig-user-id}/media",
            "method":
                "POST",
            "supports_idempotency":
                True,
            "resolves_credentials":
                False,
            "uploads_media":
                False,
            "creates_media_container":
                False,
            "publishes_media":
                False,
        }

    def execute(self, request):
        item = (
            validate_instagram_request(
                request
            )
        )

        return {
            "request_id":
                item["request_id"],
            "adapter_id":
                self.adapter_id,
            "channel":
                self.channel,
            "status":
                "SUCCESS",
            "execution_mode":
                EXECUTION_MODE_NO_NETWORK,
            "idempotency_key":
                item[
                    "idempotency_key"
                ],
            "provider_reference":
                (
                    "mock-instagram://"
                    + item[
                        "idempotency_key"
                    ]
                ),
            "message":
                "MOCK_INSTAGRAM_MEDIA_VALIDATED",
            "error_code":
                "",
            "retryable":
                False,
            "executed_at":
                utc_now(),
            "network_used":
                False,
        }
