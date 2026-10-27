# -*- coding: utf-8 -*-
"""Phase 3-B channel credential policy registry."""

from __future__ import annotations

from copy import deepcopy


_DEFAULT_POLICIES = {
    "WORDPRESS": {
        "channel": "WORDPRESS",
        "credential_types": {
            "APP_PASSWORD_REF",
            "OAUTH_ACCESS_TOKEN_REF",
        },
        "allowed_scopes": {
            "posts:write",
            "media:write",
        },
        "required_scopes": {
            "posts:write",
        },
        "expiry_required": True,
        # WordPress.com OAuth access tokens carry no expiry; validated when one is supplied.
        "expiry_optional_credential_types": {
            "OAUTH_ACCESS_TOKEN_REF",
        },
        "rotation_statuses": {
            "ACTIVE",
            "ROTATING",
        },
    },
    "FACEBOOK": {
        "channel": "FACEBOOK",
        "credential_types": {
            "PAGE_ACCESS_TOKEN_REF",
        },
        "allowed_scopes": {
            "pages_manage_posts",
        },
        "required_scopes": {
            "pages_manage_posts",
        },
        "expiry_required": True,
        "rotation_statuses": {
            "ACTIVE",
            "ROTATING",
        },
    },
    "INSTAGRAM": {
        "channel": "INSTAGRAM",
        "credential_types": {
            "IG_USER_TOKEN_REF",
        },
        "allowed_scopes": {
            "instagram_content_publish",
        },
        "required_scopes": {
            "instagram_content_publish",
        },
        "expiry_required": True,
        "rotation_statuses": {
            "ACTIVE",
            "ROTATING",
        },
    },
    "TELEGRAM": {
        "channel": "TELEGRAM",
        "credential_types": {
            "BOT_TOKEN_REF",
        },
        "allowed_scopes": {
            "messages:send",
        },
        "required_scopes": {
            "messages:send",
        },
        "expiry_required": True,
        "rotation_statuses": {
            "ACTIVE",
            "ROTATING",
        },
    },
    "GENERIC": {
        "channel": "GENERIC",
        "credential_types": {
            "GENERIC_CREDENTIAL_REF",
        },
        "allowed_scopes": {
            "publish:mock",
        },
        "required_scopes": {
            "publish:mock",
        },
        "expiry_required": True,
        "rotation_statuses": {
            "ACTIVE",
            "ROTATING",
        },
    },
}


class CredentialPolicyRegistry:
    def __init__(self, policies=None):
        source = (
            policies
            if policies is not None
            else _DEFAULT_POLICIES
        )
        self._policies = {
            str(channel).strip().upper():
                deepcopy(policy)
            for channel, policy
            in source.items()
        }

    def get_policy(self, channel):
        normalized = str(
            channel or ""
        ).strip().upper()
        policy = self._policies.get(
            normalized
        )
        if policy is None:
            raise ValueError(
                "CREDENTIAL_POLICY_NOT_FOUND"
            )

        item = deepcopy(policy)
        item["credential_types"] = sorted(
            item["credential_types"]
        )
        item["allowed_scopes"] = sorted(
            item["allowed_scopes"]
        )
        item["required_scopes"] = sorted(
            item["required_scopes"]
        )
        item["rotation_statuses"] = sorted(
            item["rotation_statuses"]
        )
        return item

    def channels(self):
        return tuple(
            sorted(self._policies)
        )
