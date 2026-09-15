# -*- coding: utf-8 -*-
"""Dedicated Facebook mock publisher adapter for Phase 3-E."""

from __future__ import annotations

from publisher_adapter import (
    PublisherAdapter,
)
from src.foundations.publishing_contracts import (
    EXECUTION_MODE_NO_NETWORK,
    utc_now,
)
from src.foundations.facebook_adapter_contracts import (
    validate_facebook_request,
)


class FacebookMockPublisherAdapter(
    PublisherAdapter
):
    adapter_id = "MOCK_FACEBOOK"
    channel = "FACEBOOK"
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
            "published":
                False,
            "resource":
                "/{page-id}/feed",
            "method":
                "POST",
            "supports_idempotency":
                True,
            "resolves_credentials":
                False,
            "uploads_media":
                False,
        }

    def execute(self, request):
        item = (
            validate_facebook_request(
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
                    "mock-facebook://"
                    + item[
                        "idempotency_key"
                    ]
                ),
            "message":
                "MOCK_FACEBOOK_FEED_VALIDATED",
            "error_code":
                "",
            "retryable":
                False,
            "executed_at":
                utc_now(),
            "network_used":
                False,
        }
