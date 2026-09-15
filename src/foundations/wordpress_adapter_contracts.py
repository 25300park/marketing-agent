# -*- coding: utf-8 -*-
"""Strict WordPress preview contract for Phase 3-D.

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


def validate_wordpress_preview(
    preview,
):
    if not isinstance(preview, dict):
        raise ValueError(
            "WORDPRESS_PREVIEW_INVALID"
        )

    item = deepcopy(preview)

    if str(
        item.get("adapter", "")
    ).strip().upper() != "WORDPRESS":
        raise ValueError(
            "WORDPRESS_ADAPTER_INVALID"
        )

    item["target_ref"] = _required_text(
        item.get("target_ref"),
        "WORDPRESS_TARGET_REQUIRED",
    )

    if str(
        item.get("method", "")
    ).strip().upper() != "POST":
        raise ValueError(
            "WORDPRESS_METHOD_INVALID"
        )
    item["method"] = "POST"

    if str(
        item.get("resource", "")
    ).strip() != "/wp/v2/posts":
        raise ValueError(
            "WORDPRESS_RESOURCE_INVALID"
        )
    item["resource"] = "/wp/v2/posts"

    body = item.get("body")
    if not isinstance(body, dict):
        raise ValueError(
            "WORDPRESS_BODY_INVALID"
        )
    body = deepcopy(body)

    body["title"] = _required_text(
        body.get("title"),
        "WORDPRESS_TITLE_REQUIRED",
    )
    body["content"] = _required_text(
        body.get("content"),
        "WORDPRESS_CONTENT_REQUIRED",
    )

    if str(
        body.get("status", "")
    ).strip().lower() != "draft":
        raise ValueError(
            "WORDPRESS_DRAFT_STATUS_REQUIRED"
        )
    body["status"] = "draft"
    item["body"] = body

    asset_ids = item.get("asset_ids")
    if not isinstance(asset_ids, list):
        raise ValueError(
            "WORDPRESS_ASSET_IDS_INVALID"
        )
    item["asset_ids"] = [
        str(value).strip()
        for value in asset_ids
        if str(value).strip()
    ]

    if item.get("execute") is not False:
        raise ValueError(
            "WORDPRESS_EXECUTE_MUST_BE_FALSE"
        )
    item["execute"] = False

    return item


def validate_wordpress_request(
    request,
):
    item = validate_publish_request(
        request
    )
    if item["channel"] != "WORDPRESS":
        raise ValueError(
            "WORDPRESS_CHANNEL_REQUIRED"
        )

    item = deepcopy(item)
    item["preview_payload"] = (
        validate_wordpress_preview(
            item["preview_payload"]
        )
    )
    return item
