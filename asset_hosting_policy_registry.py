# -*- coding: utf-8 -*-
"""Policy/provider registry for Phase 3-C mock asset hosting."""

from __future__ import annotations

from copy import deepcopy

from src.foundations.asset_hosting_contracts import (
    EXECUTION_MODE_NO_NETWORK,
    SUPPORTED_MIME_TYPES,
)
from asset_hosting_provider import (
    AssetHostingProvider,
)
from mock_asset_hosting_provider import (
    MockAssetHostingProvider,
)


_DEFAULT_POLICIES = {
    "MOCK_PUBLIC_ASSET": {
        "policy_id":
            "MOCK_PUBLIC_ASSET",
        "execution_mode":
            EXECUTION_MODE_NO_NETWORK,
        "public_url_scheme":
            "https",
        "allowed_public_host":
            "mock-assets.invalid",
        "allowed_mime_types":
            sorted(
                SUPPORTED_MIME_TYPES
            ),
        "checksum_required":
            True,
        "required_asset_status":
            "READY",
        "source_content_version_required":
            True,
        "asset_version_required":
            True,
    },
}


class AssetHostingPolicyRegistry:
    def __init__(
        self,
        policies=None,
        register_defaults=True,
    ):
        source = (
            policies
            if policies is not None
            else _DEFAULT_POLICIES
        )
        self._policies = {
            str(key).strip().upper():
                deepcopy(value)
            for key, value
            in source.items()
        }
        self._providers = {}

        if register_defaults:
            self.register_provider(
                MockAssetHostingProvider()
            )

    def get_policy(self, policy_id):
        normalized = str(
            policy_id or ""
        ).strip().upper()
        policy = self._policies.get(
            normalized
        )
        if policy is None:
            raise ValueError(
                "ASSET_HOSTING_POLICY_NOT_FOUND"
            )
        return deepcopy(policy)

    def register_provider(
        self,
        provider,
    ):
        if not isinstance(
            provider,
            AssetHostingProvider,
        ):
            raise ValueError(
                "ASSET_HOSTING_PROVIDER_INVALID"
            )

        provider_id = str(
            provider.provider_id or ""
        ).strip().upper()
        if not provider_id:
            raise ValueError(
                "ASSET_HOSTING_PROVIDER_INVALID"
            )

        if (
            str(
                provider.execution_mode
            ).strip()
            != EXECUTION_MODE_NO_NETWORK
        ):
            raise ValueError(
                "ASSET_HOSTING_NETWORK_MODE_FORBIDDEN"
            )

        capabilities = (
            provider.capabilities()
        )
        if not isinstance(
            capabilities,
            dict,
        ):
            raise ValueError(
                "ASSET_HOSTING_PROVIDER_INVALID"
            )
        if (
            str(
                capabilities.get(
                    "execution_mode",
                    "",
                )
            ).strip()
            != EXECUTION_MODE_NO_NETWORK
        ):
            raise ValueError(
                "ASSET_HOSTING_NETWORK_MODE_FORBIDDEN"
            )

        if provider_id in self._providers:
            raise ValueError(
                "ASSET_HOSTING_PROVIDER_DUPLICATE"
            )

        self._providers[
            provider_id
        ] = provider
        return provider

    def resolve_provider(
        self,
        provider_id,
    ):
        normalized = str(
            provider_id or ""
        ).strip().upper()
        provider = self._providers.get(
            normalized
        )
        if provider is None:
            raise ValueError(
                "ASSET_HOSTING_PROVIDER_NOT_FOUND"
            )
        return provider
