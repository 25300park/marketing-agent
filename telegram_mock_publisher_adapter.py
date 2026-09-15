# -*- coding: utf-8 -*-
"""Dedicated Telegram mock publisher adapter for Phase 3-G."""

from __future__ import annotations

from publisher_adapter import (
    PublisherAdapter,
)
from src.foundations.publishing_contracts import (
    EXECUTION_MODE_NO_NETWORK,
    utc_now,
)
from src.foundations.telegram_adapter_contracts import (
    validate_telegram_request,
)


class TelegramMockPublisherAdapter(
    PublisherAdapter
):
    adapter_id = "MOCK_TELEGRAM"
    channel = "TELEGRAM"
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
            "resource":
                "/sendMessage",
            "method":
                "POST",
            "disable_notification":
                True,
            "supports_idempotency":
                True,
            "resolves_credentials":
                False,
            "uploads_media":
                False,
            "sends_messages":
                False,
        }

    def execute(self, request):
        item = (
            validate_telegram_request(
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
                    "mock-telegram://"
                    + item[
                        "idempotency_key"
                    ]
                ),
            "message":
                "MOCK_TELEGRAM_SENDMESSAGE_VALIDATED",
            "error_code":
                "",
            "retryable":
                False,
            "executed_at":
                utc_now(),
            "network_used":
                False,
        }
