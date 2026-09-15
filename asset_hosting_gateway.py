# -*- coding: utf-8 -*-
"""Phase 3-C NO_NETWORK / MOCK-ONLY asset hosting gateway."""

from __future__ import annotations

from src.foundations.asset_hosting_contracts import (
    EXECUTION_MODE_NO_NETWORK,
    SUPPORTED_MIME_TYPES,
    derive_hosting_key,
    safe_filename,
    validate_hosted_asset,
    validate_hosting_request,
)
from asset_hosting_policy_registry import (
    AssetHostingPolicyRegistry,
)


class AssetHostingGateway:
    def __init__(
        self,
        store,
        policy_registry=None,
    ):
        self.store = store
        self.policy_registry = (
            policy_registry
            or AssetHostingPolicyRegistry()
        )

    def _load_ready_asset(
        self,
        asset_id,
        policy,
    ):
        asset = (
            self.store
            .get_marketing_asset(
                asset_id
            )
        )
        if asset is None:
            raise ValueError(
                "ASSET_HOSTING_ASSET_NOT_FOUND"
            )

        if (
            str(
                asset.get(
                    "status",
                    "",
                )
            ).strip().upper()
            != str(
                policy.get(
                    "required_asset_status",
                    "READY",
                )
            ).strip().upper()
        ):
            raise ValueError(
                "ASSET_HOSTING_REQUIRES_READY"
            )

        if not str(
            asset.get(
                "checksum",
                "",
            )
        ).strip():
            raise ValueError(
                "ASSET_HOSTING_CHECKSUM_REQUIRED"
            )

        mime_type = str(
            asset.get(
                "mime_type",
                "",
            )
        ).strip().lower()
        if not mime_type:
            raise ValueError(
                "ASSET_HOSTING_MIME_REQUIRED"
            )
        if (
            mime_type
            not in set(
                policy.get(
                    "allowed_mime_types",
                    SUPPORTED_MIME_TYPES,
                )
            )
        ):
            raise ValueError(
                "ASSET_HOSTING_MIME_UNSUPPORTED"
            )

        if (
            not str(
                asset.get(
                    "asset_id",
                    "",
                )
            ).strip()
            or not str(
                asset.get(
                    "content_id",
                    "",
                )
            ).strip()
        ):
            raise ValueError(
                "ASSET_HOSTING_PROVENANCE_INVALID"
            )

        try:
            source_version = int(
                asset.get(
                    "source_content_version",
                    0,
                )
            )
            asset_version = int(
                asset.get(
                    "version",
                    0,
                )
            )
        except Exception as exc:
            raise ValueError(
                "ASSET_HOSTING_PROVENANCE_INVALID"
            ) from exc

        if (
            source_version < 1
            or asset_version < 1
        ):
            raise ValueError(
                "ASSET_HOSTING_PROVENANCE_INVALID"
            )

        if not str(
            asset.get(
                "storage_uri",
                "",
            )
        ).strip():
            raise ValueError(
                "ASSET_HOSTING_STORAGE_URI_REQUIRED"
            )

        return asset

    def build_request(
        self,
        asset_id,
        policy_id="MOCK_PUBLIC_ASSET",
        provider_id="MOCK_ASSET_HOST",
        metadata=None,
    ):
        policy = (
            self.policy_registry
            .get_policy(policy_id)
        )
        if (
            str(
                policy.get(
                    "execution_mode",
                    "",
                )
            ).strip()
            != EXECUTION_MODE_NO_NETWORK
        ):
            raise ValueError(
                "ASSET_HOSTING_NETWORK_MODE_FORBIDDEN"
            )

        asset = self._load_ready_asset(
            asset_id,
            policy,
        )
        hosting_key = derive_hosting_key(
            asset
        )

        request = {
            "request_id":
                f"HOST-{hosting_key}",
            "execution_mode":
                EXECUTION_MODE_NO_NETWORK,
            "hosting_key":
                hosting_key,
            "policy_id":
                str(
                    policy["policy_id"]
                ),
            "provider_id":
                str(
                    provider_id
                ).strip().upper(),
            "asset_id":
                asset["asset_id"],
            "content_id":
                asset["content_id"],
            "source_content_version":
                int(
                    asset[
                        "source_content_version"
                    ]
                ),
            "asset_version":
                int(
                    asset["version"]
                ),
            "checksum":
                str(
                    asset["checksum"]
                ).strip(),
            "mime_type":
                str(
                    asset["mime_type"]
                ).strip().lower(),
            "storage_uri":
                str(
                    asset["storage_uri"]
                ).strip(),
            "safe_filename":
                safe_filename(asset),
            "metadata":
                dict(metadata or {}),
        }
        return validate_hosting_request(
            request
        )

    def host_asset(
        self,
        asset_id,
        policy_id="MOCK_PUBLIC_ASSET",
        provider_id="MOCK_ASSET_HOST",
        metadata=None,
    ):
        policy = (
            self.policy_registry
            .get_policy(policy_id)
        )
        request = self.build_request(
            asset_id,
            policy_id=policy_id,
            provider_id=provider_id,
            metadata=metadata,
        )

        provider = (
            self.policy_registry
            .resolve_provider(
                provider_id
            )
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

        try:
            raw = provider.host(request)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(
                "ASSET_HOSTING_PROVIDER_EXECUTION_FAILED"
            ) from exc

        hosted = validate_hosted_asset(
            raw,
            policy,
        )

        if (
            hosted["provider_id"]
            != str(
                provider.provider_id
            ).strip().upper()
            or hosted["request_id"]
                != request["request_id"]
            or hosted["hosting_key"]
                != request["hosting_key"]
            or hosted["asset_id"]
                != request["asset_id"]
            or hosted["content_id"]
                != request["content_id"]
            or hosted[
                "source_content_version"
            ]
                != request[
                    "source_content_version"
                ]
            or hosted["asset_version"]
                != request["asset_version"]
            or hosted["checksum"]
                != request["checksum"]
            or hosted["mime_type"]
                != request["mime_type"]
        ):
            raise ValueError(
                "ASSET_HOSTING_PROVENANCE_MISMATCH"
            )

        return {
            "request": request,
            "policy": policy,
            "provider": {
                "provider_id":
                    provider.provider_id,
                "execution_mode":
                    provider.execution_mode,
                "capabilities":
                    provider.capabilities(),
            },
            "hosted_asset": hosted,
        }
