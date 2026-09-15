# -*- coding: utf-8 -*-
"""Dedicated WordPress mock publisher adapter for Phase 3-D."""

from __future__ import annotations

from publisher_adapter import (
    PublisherAdapter,
)
from src.foundations.publishing_contracts import (
    EXECUTION_MODE_NO_NETWORK,
    utc_now,
)
from src.foundations.wordpress_adapter_contracts import (
    validate_wordpress_request,
)


class WordPressMockPublisherAdapter(
    PublisherAdapter
):
    adapter_id = "MOCK_WORDPRESS"
    channel = "WORDPRESS"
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
            "draft_only":
                True,
            "resource":
                "/wp/v2/posts",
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
            validate_wordpress_request(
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
                    "mock-wordpress://"
                    + item[
                        "idempotency_key"
                    ]
                ),
            "message":
                "MOCK_WORDPRESS_DRAFT_VALIDATED",
            "error_code":
                "",
            "retryable":
                False,
            "executed_at":
                utc_now(),
            "network_used":
                False,
        }
