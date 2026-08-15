# -*- coding: utf-8 -*-
"""Canonical Phase 3-C asset-hosting contracts.

This module is intentionally NO_NETWORK / MOCK-ONLY.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import re
from urllib.parse import urlsplit


EXECUTION_MODE_NO_NETWORK = "NO_NETWORK"

SUPPORTED_MIME_TYPES = frozenset({
    "image/jpeg",
    "image/png",
    "image/webp",
})

_MIME_EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def canonical_json(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def sha256_json(value):
    return hashlib.sha256(
        canonical_json(value).encode("utf-8")
    ).hexdigest()


def utc_now():
    return datetime.now(
        timezone.utc
    ).isoformat(timespec="seconds")


def _positive_int(value, code):
    try:
        parsed = int(value)
    except Exception as exc:
        raise ValueError(code) from exc
    if parsed < 1:
        raise ValueError(code)
    return parsed


def _required_text(value, code):
    text = str(value or "").strip()
    if not text:
        raise ValueError(code)
    return text


def _safe_component(value):
    text = re.sub(
        r"[^A-Za-z0-9._-]+",
        "-",
        str(value or "").strip(),
    ).strip("-._")
    return text or "asset"


def safe_filename(asset):
    if not isinstance(asset, dict):
        raise ValueError(
            "ASSET_HOSTING_REQUEST_INVALID"
        )
    mime_type = str(
        asset.get("mime_type", "")
    ).strip().lower()
    extension = _MIME_EXTENSIONS.get(
        mime_type
    )
    if extension is None:
        raise ValueError(
            "ASSET_HOSTING_MIME_UNSUPPORTED"
        )
    return (
        _safe_component(
            asset.get("asset_id")
        )
        + "-v"
        + str(
            _positive_int(
                asset.get("version"),
                "ASSET_HOSTING_PROVENANCE_INVALID",
            )
        )
        + extension
    )


def derive_hosting_key(asset):
    if not isinstance(asset, dict):
        raise ValueError(
            "ASSET_HOSTING_PROVENANCE_INVALID"
        )

    payload = {
        "asset_id": _required_text(
            asset.get("asset_id"),
            "ASSET_HOSTING_PROVENANCE_INVALID",
        ),
        "content_id": _required_text(
            asset.get("content_id"),
            "ASSET_HOSTING_PROVENANCE_INVALID",
        ),
        "source_content_version":
            _positive_int(
                asset.get(
                    "source_content_version"
                ),
                "ASSET_HOSTING_PROVENANCE_INVALID",
            ),
        "asset_version":
            _positive_int(
                asset.get("version"),
                "ASSET_HOSTING_PROVENANCE_INVALID",
            ),
        "checksum": _required_text(
            asset.get("checksum"),
            "ASSET_HOSTING_CHECKSUM_REQUIRED",
        ),
        "mime_type": _required_text(
            asset.get("mime_type"),
            "ASSET_HOSTING_MIME_REQUIRED",
        ).lower(),
    }

    if (
        payload["mime_type"]
        not in SUPPORTED_MIME_TYPES
    ):
        raise ValueError(
            "ASSET_HOSTING_MIME_UNSUPPORTED"
        )

    return sha256_json(payload)


def validate_hosting_request(payload):
    if not isinstance(payload, dict):
        raise ValueError(
            "ASSET_HOSTING_REQUEST_INVALID"
        )

    item = dict(payload)
    required = (
        "request_id",
        "execution_mode",
        "hosting_key",
        "policy_id",
        "provider_id",
        "asset_id",
        "content_id",
        "source_content_version",
        "asset_version",
        "checksum",
        "mime_type",
        "storage_uri",
        "safe_filename",
        "metadata",
    )
    if any(key not in item for key in required):
        raise ValueError(
            "ASSET_HOSTING_REQUEST_INVALID"
        )

    if (
        str(item["execution_mode"]).strip()
        != EXECUTION_MODE_NO_NETWORK
    ):
        raise ValueError(
            "ASSET_HOSTING_NETWORK_MODE_FORBIDDEN"
        )

    for forbidden in (
        "bytes",
        "raw_bytes",
        "file_bytes",
        "content_bytes",
        "binary",
    ):
        if forbidden in item:
            raise ValueError(
                "ASSET_HOSTING_RAW_BYTES_FORBIDDEN"
            )

    for key in (
        "request_id",
        "hosting_key",
        "policy_id",
        "provider_id",
        "asset_id",
        "content_id",
        "checksum",
        "storage_uri",
        "safe_filename",
    ):
        item[key] = _required_text(
            item.get(key),
            "ASSET_HOSTING_REQUEST_INVALID",
        )

    if (
        len(item["hosting_key"]) != 64
        or any(
            c not in "0123456789abcdef"
            for c in item[
                "hosting_key"
            ].lower()
        )
    ):
        raise ValueError(
            "ASSET_HOSTING_REQUEST_INVALID"
        )
    item["hosting_key"] = (
        item["hosting_key"].lower()
    )

    item["source_content_version"] = (
        _positive_int(
            item["source_content_version"],
            "ASSET_HOSTING_PROVENANCE_INVALID",
        )
    )
    item["asset_version"] = (
        _positive_int(
            item["asset_version"],
            "ASSET_HOSTING_PROVENANCE_INVALID",
        )
    )

    item["mime_type"] = _required_text(
        item["mime_type"],
        "ASSET_HOSTING_MIME_REQUIRED",
    ).lower()
    if (
        item["mime_type"]
        not in SUPPORTED_MIME_TYPES
    ):
        raise ValueError(
            "ASSET_HOSTING_MIME_UNSUPPORTED"
        )

    if not isinstance(
        item["metadata"],
        dict,
    ):
        raise ValueError(
            "ASSET_HOSTING_REQUEST_INVALID"
        )

    return item


def validate_public_url(
    url,
    policy,
    hosting_key,
):
    text = _required_text(
        url,
        "ASSET_HOSTING_PUBLIC_URL_INVALID",
    )
    if not isinstance(policy, dict):
        raise ValueError(
            "ASSET_HOSTING_POLICY_INVALID"
        )

    try:
        parsed = urlsplit(text)
    except Exception as exc:
        raise ValueError(
            "ASSET_HOSTING_PUBLIC_URL_INVALID"
        ) from exc

    expected_scheme = str(
        policy.get(
            "public_url_scheme",
            "",
        )
    ).strip().lower()
    expected_host = str(
        policy.get(
            "allowed_public_host",
            "",
        )
    ).strip().lower()

    if (
        parsed.scheme.lower()
        != expected_scheme
        or parsed.scheme.lower() != "https"
        or parsed.hostname is None
        or parsed.hostname.lower()
            != expected_host
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or str(hosting_key)
            not in parsed.path
    ):
        raise ValueError(
            "ASSET_HOSTING_PUBLIC_URL_INVALID"
        )

    if parsed.hostname.lower() in {
        "localhost",
        "127.0.0.1",
        "::1",
    }:
        raise ValueError(
            "ASSET_HOSTING_PUBLIC_URL_INVALID"
        )

    return text


def validate_hosted_asset(
    payload,
    policy,
):
    if not isinstance(payload, dict):
        raise ValueError(
            "ASSET_HOSTING_PROVIDER_RESULT_INVALID"
        )

    item = dict(payload)
    required = (
        "request_id",
        "hosting_key",
        "provider_id",
        "policy_id",
        "asset_id",
        "content_id",
        "source_content_version",
        "asset_version",
        "checksum",
        "mime_type",
        "public_url",
        "provider_reference",
        "execution_mode",
        "network_used",
        "hosted_at",
    )
    if any(key not in item for key in required):
        raise ValueError(
            "ASSET_HOSTING_PROVIDER_RESULT_INVALID"
        )

    if (
        str(item["execution_mode"]).strip()
        != EXECUTION_MODE_NO_NETWORK
        or item["network_used"] is not False
    ):
        raise ValueError(
            "ASSET_HOSTING_NETWORK_MODE_FORBIDDEN"
        )

    for key in (
        "request_id",
        "hosting_key",
        "provider_id",
        "policy_id",
        "asset_id",
        "content_id",
        "checksum",
        "provider_reference",
        "hosted_at",
    ):
        item[key] = _required_text(
            item.get(key),
            "ASSET_HOSTING_PROVIDER_RESULT_INVALID",
        )

    item["source_content_version"] = (
        _positive_int(
            item["source_content_version"],
            "ASSET_HOSTING_PROVENANCE_INVALID",
        )
    )
    item["asset_version"] = (
        _positive_int(
            item["asset_version"],
            "ASSET_HOSTING_PROVENANCE_INVALID",
        )
    )

    item["mime_type"] = _required_text(
        item["mime_type"],
        "ASSET_HOSTING_MIME_REQUIRED",
    ).lower()
    allowed_mime_types = set(
        policy.get(
            "allowed_mime_types",
            [],
        )
    )
    if (
        item["mime_type"]
        not in allowed_mime_types
    ):
        raise ValueError(
            "ASSET_HOSTING_MIME_UNSUPPORTED"
        )

    if (
        item["policy_id"]
        != str(
            policy.get(
                "policy_id",
                "",
            )
        )
    ):
        raise ValueError(
            "ASSET_HOSTING_POLICY_MISMATCH"
        )

    item["public_url"] = (
        validate_public_url(
            item["public_url"],
            policy,
            item["hosting_key"],
        )
    )

    return item
