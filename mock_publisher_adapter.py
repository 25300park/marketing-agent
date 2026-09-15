# -*- coding: utf-8 -*-
"""Deterministic NO_NETWORK mock publisher adapter."""

from __future__ import annotations

from publisher_adapter import PublisherAdapter
from src.foundations.publishing_contracts import (
    EXECUTION_MODE_NO_NETWORK,
    normalize_channel,
    utc_now,
    validate_publish_request,
)


class MockPublisherAdapter(PublisherAdapter):
    execution_mode = (
        EXECUTION_MODE_NO_NETWORK
    )

    def __init__(
        self,
        channel,
        adapter_id=None,
    ):
        self.channel = normalize_channel(
            channel
        )
        self.adapter_id = str(
            adapter_id
            or f"MOCK_{self.channel}"
        ).strip()

    def capabilities(self):
        return {
            "adapter_id": self.adapter_id,
            "channel": self.channel,
            "execution_mode":
                self.execution_mode,
            "mock_only": True,
            "network_allowed": False,
            "supports_idempotency": True,
            "supports_assets": True,
            "supports_credential_ref": True,
        }

    def execute(self, request):
        request = validate_publish_request(
            request
        )
        metadata = request.get(
            "metadata",
            {},
        )
        outcome = str(
            metadata.get(
                "mock_outcome",
                "SUCCESS",
            )
        ).strip().upper()

        if outcome not in {
            "SUCCESS",
            "FAILED",
            "BLOCKED",
        }:
            outcome = "FAILED"

        error_code = ""
        message = "MOCK_SUCCESS"
        retryable = False

        if outcome != "SUCCESS":
            error_code = str(
                metadata.get(
                    "mock_error_code",
                    "MOCK_FAILURE",
                )
            ).strip().upper()
            message = str(
                metadata.get(
                    "mock_message",
                    outcome,
                )
            )

        return {
            "request_id":
                request["request_id"],
            "adapter_id":
                self.adapter_id,
            "channel":
                self.channel,
            "status":
                outcome,
            "execution_mode":
                EXECUTION_MODE_NO_NETWORK,
            "idempotency_key":
                request["idempotency_key"],
            "provider_reference":
                (
                    "mock://"
                    + self.channel.lower()
                    + "/"
                    + request["idempotency_key"][:16]
                ),
            "message":
                message,
            "error_code":
                error_code,
            "retryable":
                retryable,
            "executed_at":
                utc_now(),
            "network_used":
                False,
        }
