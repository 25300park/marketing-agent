# -*- coding: utf-8 -*-
"""Phase 3-B credential policy validation and audit-safe sanitization."""

from __future__ import annotations

from src.foundations.credential_contracts import (
    assert_no_raw_secret,
    parse_credential_ref,
    parse_expiry,
    redact_credential_ref,
    utc_now,
)
from credential_policy_registry import (
    CredentialPolicyRegistry,
)


_ALLOWED_METADATA_FIELDS = {
    "channel",
    "credential_type",
    "scopes",
    "expires_at",
    "rotation_status",
    "label",
}


class CredentialSecurityService:
    def __init__(self, registry=None):
        self.registry = (
            registry
            or CredentialPolicyRegistry()
        )

    def validate(
        self,
        *,
        channel,
        credential_ref,
        credential_metadata,
    ):
        target_channel = str(
            channel or ""
        ).strip().upper()
        metadata = dict(
            credential_metadata or {}
        )

        assert_no_raw_secret(metadata)

        extra = (
            set(metadata)
            - _ALLOWED_METADATA_FIELDS
        )
        if extra:
            raise ValueError(
                "CREDENTIAL_METADATA_FIELD_INVALID"
            )

        parsed = parse_credential_ref(
            credential_ref
        )
        if (
            parsed["channel"]
            != target_channel
        ):
            raise ValueError(
                "CREDENTIAL_CHANNEL_MISMATCH"
            )

        metadata_channel = str(
            metadata.get(
                "channel",
                "",
            )
        ).strip().upper()
        if (
            metadata_channel
            and metadata_channel
                != target_channel
        ):
            raise ValueError(
                "CREDENTIAL_CHANNEL_MISMATCH"
            )

        policy = self.registry.get_policy(
            target_channel
        )

        credential_type = str(
            metadata.get(
                "credential_type",
                "",
            )
        ).strip().upper()
        if (
            credential_type
            not in set(
                policy[
                    "credential_types"
                ]
            )
        ):
            raise ValueError(
                "CREDENTIAL_TYPE_INVALID"
            )

        raw_scopes = metadata.get(
            "scopes",
            [],
        )
        if not isinstance(
            raw_scopes,
            (list, tuple, set),
        ):
            raise ValueError(
                "CREDENTIAL_SCOPE_INVALID"
            )
        scopes = {
            str(scope).strip()
            for scope in raw_scopes
            if str(scope).strip()
        }

        allowed_scopes = set(
            policy["allowed_scopes"]
        )
        required_scopes = set(
            policy["required_scopes"]
        )

        if not scopes.issubset(
            allowed_scopes
        ):
            raise ValueError(
                "CREDENTIAL_SCOPE_INVALID"
            )
        if not required_scopes.issubset(
            scopes
        ):
            raise ValueError(
                "CREDENTIAL_REQUIRED_SCOPE_MISSING"
            )

        expires_at = metadata.get(
            "expires_at",
            "",
        )
        expiry_optional = credential_type in set(
            policy.get(
                "expiry_optional_credential_types",
                (),
            )
        )
        if policy["expiry_required"] and not (
            expiry_optional
            and not str(expires_at or "").strip()
        ):
            expiry = parse_expiry(
                expires_at
            )
            if expiry <= utc_now():
                raise ValueError(
                    "CREDENTIAL_EXPIRED"
                )

        rotation_status = str(
            metadata.get(
                "rotation_status",
                "",
            )
        ).strip().upper()
        if (
            rotation_status
            not in set(
                policy[
                    "rotation_statuses"
                ]
            )
        ):
            raise ValueError(
                "CREDENTIAL_ROTATION_STATUS_INVALID"
            )

        label = str(
            metadata.get(
                "label",
                "",
            )
        ).strip()
        assert_no_raw_secret(label)

        return {
            "valid": True,
            "channel": target_channel,
            "credential_ref_redacted":
                redact_credential_ref(
                    credential_ref
                ),
            "credential_type":
                credential_type,
            "scopes":
                sorted(scopes),
            "expires_at":
                str(expires_at),
            "rotation_status":
                rotation_status,
            "label":
                label,
            "secret_resolved":
                False,
            "network_used":
                False,
        }
