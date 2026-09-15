# -*- coding: utf-8 -*-
"""Deterministic Phase 3-C mock asset hosting provider."""

from __future__ import annotations

from src.foundations.asset_hosting_contracts import (
    EXECUTION_MODE_NO_NETWORK,
    utc_now,
    validate_hosting_request,
)
from asset_hosting_provider import (
    AssetHostingProvider,
)


class MockAssetHostingProvider(
    AssetHostingProvider
):
    provider_id = "MOCK_ASSET_HOST"
    execution_mode = (
        EXECUTION_MODE_NO_NETWORK
    )

    def capabilities(self):
        return {
            "provider_id":
                self.provider_id,
            "execution_mode":
                self.execution_mode,
            "mock_only": True,
            "network_allowed": False,
            "reads_asset_bytes": False,
            "writes_files": False,
            "probes_urls": False,
        }

    def host(self, request):
        item = validate_hosting_request(
            request
        )
        public_url = (
            "https://mock-assets.invalid/"
            + item["hosting_key"]
            + "/"
            + item["safe_filename"]
        )
        return {
            "request_id":
                item["request_id"],
            "hosting_key":
                item["hosting_key"],
            "provider_id":
                self.provider_id,
            "policy_id":
                item["policy_id"],
            "asset_id":
                item["asset_id"],
            "content_id":
                item["content_id"],
            "source_content_version":
                item[
                    "source_content_version"
                ],
            "asset_version":
                item["asset_version"],
            "checksum":
                item["checksum"],
            "mime_type":
                item["mime_type"],
            "public_url":
                public_url,
            "provider_reference":
                (
                    "mock-host://"
                    + item["hosting_key"]
                ),
            "execution_mode":
                EXECUTION_MODE_NO_NETWORK,
            "network_used":
                False,
            "hosted_at":
                utc_now(),
        }
