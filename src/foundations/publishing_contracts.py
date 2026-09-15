# -*- coding: utf-8 -*-
"""Canonical publishing contracts for Phase 3-A (NO_NETWORK / MOCK-ONLY)."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json


EXECUTION_MODE_NO_NETWORK = "NO_NETWORK"
EXECUTION_MODE_LIVE = "LIVE"

SUPPORTED_CHANNELS = frozenset({
    "WORDPRESS",
    "FACEBOOK",
    "INSTAGRAM",
    "TELEGRAM",
    "GENERIC",
})

PUBLISH_RESULT_STATUSES = frozenset({
    "SUCCESS",
    "FAILED",
    "BLOCKED",
})

PUBLISH_ERROR_CODES = frozenset({
    "",
    "ADAPTER_NOT_FOUND",
    "ADAPTER_DUPLICATE",
    "NETWORK_MODE_FORBIDDEN",
    "CHANNEL_INVALID",
    "REQUEST_INVALID",
    "AUTHORIZATION_INVALID",
    "PUBLISHER_AGENT10_REQUIRED",
    "JOB_VALIDATION_FAILED",
    "PAYLOAD_HASH_INVALID",
    "ADAPTER_EXECUTION_FAILED",
    "MOCK_FAILURE",
    "RATE_LIMIT",
    "TIMEOUT",
    "PROVIDER_ERROR",
})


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


def normalize_channel(value):
    channel = str(value or "").strip().upper()
    if channel not in SUPPORTED_CHANNELS:
        raise ValueError("CHANNEL_INVALID")
    return channel


def derive_idempotency_key(job):
    if not isinstance(job, dict):
        raise ValueError("REQUEST_INVALID")

    required = (
        "job_id",
        "approval_id",
        "content_id",
        "content_version",
        "content_hash",
        "evidence_hash",
        "channel",
        "target_ref",
        "preview_payload_hash",
    )
    if any(
        job.get(key) in (None, "")
        for key in required
    ):
        raise ValueError("REQUEST_INVALID")

    payload = {
        "job_id": str(job["job_id"]),
        "approval_id": str(job["approval_id"]),
        "content_id": str(job["content_id"]),
        "content_version": int(
            job["content_version"]
        ),
        "content_hash": str(
            job["content_hash"]
        ),
        "evidence_hash": str(
            job["evidence_hash"]
        ),
        "channel": normalize_channel(
            job["channel"]
        ),
        "target_ref": str(
            job.get("target_ref", "")
        ),
        "preview_payload_hash": str(
            job["preview_payload_hash"]
        ),
    }
    return sha256_json(payload)


def _require_sha256(value, code="REQUEST_INVALID"):
    text = str(value or "")
    if (
        len(text) != 64
        or any(
            char not in "0123456789abcdef"
            for char in text.lower()
        )
    ):
        raise ValueError(code)
    return text.lower()


def validate_publish_request(payload):
    if not isinstance(payload, dict):
        raise ValueError("REQUEST_INVALID")

    item = dict(payload)
    required = (
        "request_id",
        "execution_mode",
        "channel",
        "job_id",
        "campaign_id",
        "content_id",
        "content_version",
        "content_hash",
        "approval_id",
        "target_ref",
        "preview_payload",
        "preview_payload_hash",
        "idempotency_key",
        "publisher_agent_id",
    )
    if any(
        key not in item
        for key in required
    ):
        raise ValueError("REQUEST_INVALID")

    mode = str(item["execution_mode"]).strip().upper()
    if mode not in {EXECUTION_MODE_NO_NETWORK, EXECUTION_MODE_LIVE}:
        raise ValueError("NETWORK_MODE_FORBIDDEN")
    item["execution_mode"] = mode

    item["channel"] = normalize_channel(
        item["channel"]
    )

    if str(
        item["publisher_agent_id"]
    ).strip() not in {"10", "Agent 10"}:
        raise ValueError(
            "PUBLISHER_AGENT10_REQUIRED"
        )

    if not isinstance(
        item["preview_payload"],
        dict,
    ):
        raise ValueError("REQUEST_INVALID")

    expected_hash = sha256_json(
        item["preview_payload"]
    )
    supplied_hash = _require_sha256(
        item["preview_payload_hash"],
        "PAYLOAD_HASH_INVALID",
    )
    if supplied_hash != expected_hash:
        raise ValueError(
            "PAYLOAD_HASH_INVALID"
        )
    item[
        "preview_payload_hash"
    ] = supplied_hash

    item["idempotency_key"] = (
        _require_sha256(
            item["idempotency_key"]
        )
    )
    item["content_hash"] = (
        _require_sha256(
            item["content_hash"]
        )
    )

    try:
        item["content_version"] = int(
            item["content_version"]
        )
    except Exception as exc:
        raise ValueError(
            "REQUEST_INVALID"
        ) from exc
    if item["content_version"] < 1:
        raise ValueError("REQUEST_INVALID")

    item["request_id"] = str(
        item["request_id"]
    ).strip()
    item["job_id"] = str(
        item["job_id"]
    ).strip()
    item["campaign_id"] = str(
        item["campaign_id"]
    ).strip()
    item["content_id"] = str(
        item["content_id"]
    ).strip()
    item["approval_id"] = str(
        item["approval_id"]
    ).strip()
    item["target_ref"] = str(
        item.get("target_ref", "")
    ).strip()
    item["credential_ref"] = str(
        item.get("credential_ref", "")
    ).strip()

    credential_context = item.get(
        "credential_context",
        {},
    )
    if not isinstance(
        credential_context,
        dict,
    ):
        raise ValueError(
            "REQUEST_INVALID"
        )
    item[
        "credential_context"
    ] = credential_context

    if not all((
        item["request_id"],
        item["job_id"],
        item["campaign_id"],
        item["content_id"],
        item["approval_id"],
    )):
        raise ValueError("REQUEST_INVALID")

    assets = item.get(
        "asset_snapshot",
        [],
    )
    if not isinstance(assets, list):
        raise ValueError("REQUEST_INVALID")
    item["asset_snapshot"] = assets

    metadata = item.get("metadata", {})
    if not isinstance(metadata, dict):
        raise ValueError("REQUEST_INVALID")
    item["metadata"] = metadata

    return item


def validate_publish_result(payload):
    if not isinstance(payload, dict):
        raise ValueError(
            "ADAPTER_EXECUTION_FAILED"
        )

    item = dict(payload)
    required = (
        "request_id",
        "adapter_id",
        "channel",
        "status",
        "execution_mode",
        "idempotency_key",
        "provider_reference",
        "message",
        "error_code",
        "retryable",
        "executed_at",
        "network_used",
    )
    if any(
        key not in item
        for key in required
    ):
        raise ValueError(
            "ADAPTER_EXECUTION_FAILED"
        )

    mode = str(item["execution_mode"]).strip().upper()
    if mode == EXECUTION_MODE_NO_NETWORK:
        if item["network_used"] is not False:
            raise ValueError("NETWORK_MODE_FORBIDDEN")
    elif mode == EXECUTION_MODE_LIVE:
        if item["network_used"] is not True:
            raise ValueError("LIVE_NETWORK_EVIDENCE_REQUIRED")
    else:
        raise ValueError("NETWORK_MODE_FORBIDDEN")
    item["execution_mode"] = mode

    item["channel"] = normalize_channel(
        item["channel"]
    )
    item["status"] = str(
        item["status"]
    ).strip().upper()
    if (
        item["status"]
        not in PUBLISH_RESULT_STATUSES
    ):
        raise ValueError(
            "ADAPTER_EXECUTION_FAILED"
        )

    item["error_code"] = str(
        item.get("error_code", "")
    ).strip().upper()
    if (
        item["error_code"]
        not in PUBLISH_ERROR_CODES
    ):
        raise ValueError(
            "ADAPTER_EXECUTION_FAILED"
        )

    item["idempotency_key"] = (
        _require_sha256(
            item["idempotency_key"]
        )
    )

    item["request_id"] = str(
        item["request_id"]
    ).strip()
    item["adapter_id"] = str(
        item["adapter_id"]
    ).strip()
    if not item["request_id"] or not item["adapter_id"]:
        raise ValueError(
            "ADAPTER_EXECUTION_FAILED"
        )

    item["provider_reference"] = str(
        item.get("provider_reference", "")
    )
    item["message"] = str(
        item.get("message", "")
    )
    item["retryable"] = bool(
        item["retryable"]
    )
    item["executed_at"] = str(
        item["executed_at"]
    ).strip()
    if not item["executed_at"]:
        raise ValueError(
            "ADAPTER_EXECUTION_FAILED"
        )

    return item
