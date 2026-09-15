# -*- coding: utf-8 -*-
"""Strict Telegram sendMessage preview contract for Phase 3-G.

NO_NETWORK / MOCK-ONLY.
"""

from __future__ import annotations

from copy import deepcopy

from src.foundations.publishing_contracts import (
    validate_publish_request,
)


def _required_text(value, code):
    text = str(value or "").strip()
    if not text:
        raise ValueError(code)
    return text


def _normalize_asset_ids(values):
    if not isinstance(values, list):
        raise ValueError(
            "TELEGRAM_ASSET_IDS_INVALID"
        )

    normalized = []
    seen = set()
    for raw in values:
        asset_id = str(raw or "").strip()
        if not asset_id:
            raise ValueError(
                "TELEGRAM_ASSET_IDS_INVALID"
            )
        if asset_id in seen:
            raise ValueError(
                "TELEGRAM_ASSET_IDS_DUPLICATE"
            )
        seen.add(asset_id)
        normalized.append(asset_id)
    return normalized


def validate_telegram_preview(
    preview,
):
    if not isinstance(preview, dict):
        raise ValueError(
            "TELEGRAM_PREVIEW_INVALID"
        )

    item = deepcopy(preview)

    if str(
        item.get("adapter", "")
    ).strip().upper() != "TELEGRAM":
        raise ValueError(
            "TELEGRAM_ADAPTER_INVALID"
        )

    item["target_ref"] = _required_text(
        item.get("target_ref"),
        "TELEGRAM_TARGET_REQUIRED",
    )

    if str(
        item.get("method", "")
    ).strip().upper() != "POST":
        raise ValueError(
            "TELEGRAM_METHOD_INVALID"
        )
    item["method"] = "POST"

    if str(
        item.get("resource", "")
    ).strip() != "/sendMessage":
        raise ValueError(
            "TELEGRAM_RESOURCE_INVALID"
        )
    item["resource"] = "/sendMessage"

    body = item.get("body")
    if not isinstance(body, dict):
        raise ValueError(
            "TELEGRAM_BODY_INVALID"
        )
    body = deepcopy(body)

    body["text"] = _required_text(
        body.get("text"),
        "TELEGRAM_TEXT_REQUIRED",
    )

    if (
        body.get("disable_notification")
        is not True
    ):
        raise ValueError(
            "TELEGRAM_DISABLE_NOTIFICATION_TRUE_REQUIRED"
        )
    body["disable_notification"] = True
    item["body"] = body

    item["asset_ids"] = (
        _normalize_asset_ids(
            item.get("asset_ids")
        )
    )

    if item.get("execute") is not False:
        raise ValueError(
            "TELEGRAM_EXECUTE_MUST_BE_FALSE"
        )
    item["execute"] = False

    return item


def validate_telegram_request(
    request,
):
    item = validate_publish_request(
        request
    )
    if item["channel"] != "TELEGRAM":
        raise ValueError(
            "TELEGRAM_CHANNEL_REQUIRED"
        )

    item = deepcopy(item)
    item["preview_payload"] = (
        validate_telegram_preview(
            item["preview_payload"]
        )
    )
    return item
