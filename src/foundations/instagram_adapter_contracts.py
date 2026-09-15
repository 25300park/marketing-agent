# -*- coding: utf-8 -*-
"""Strict Instagram media preview contract for Phase 3-F.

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


def normalize_asset_ids(values, code):
    if not isinstance(values, list):
        raise ValueError(code)
    if not values:
        raise ValueError(code)

    normalized = []
    seen = set()
    for raw in values:
        asset_id = str(raw or "").strip()
        if not asset_id:
            raise ValueError(code)
        if asset_id in seen:
            raise ValueError(
                "INSTAGRAM_ASSET_IDS_DUPLICATE"
            )
        seen.add(asset_id)
        normalized.append(asset_id)

    if not normalized:
        raise ValueError(code)
    return normalized


def validate_instagram_preview(
    preview,
):
    if not isinstance(preview, dict):
        raise ValueError(
            "INSTAGRAM_PREVIEW_INVALID"
        )

    item = deepcopy(preview)

    if str(
        item.get("adapter", "")
    ).strip().upper() != "META_INSTAGRAM":
        raise ValueError(
            "INSTAGRAM_ADAPTER_INVALID"
        )

    item["target_ref"] = _required_text(
        item.get("target_ref"),
        "INSTAGRAM_TARGET_REQUIRED",
    )

    if str(
        item.get("method", "")
    ).strip().upper() != "POST":
        raise ValueError(
            "INSTAGRAM_METHOD_INVALID"
        )
    item["method"] = "POST"

    if str(
        item.get("resource", "")
    ).strip() != "/{ig-user-id}/media":
        raise ValueError(
            "INSTAGRAM_RESOURCE_INVALID"
        )
    item["resource"] = "/{ig-user-id}/media"

    body = item.get("body")
    if not isinstance(body, dict):
        raise ValueError(
            "INSTAGRAM_BODY_INVALID"
        )
    body = deepcopy(body)

    body["caption"] = _required_text(
        body.get("caption"),
        "INSTAGRAM_CAPTION_REQUIRED",
    )

    top_asset_ids = normalize_asset_ids(
        item.get("asset_ids"),
        "INSTAGRAM_ASSET_IDS_REQUIRED",
    )
    body_asset_ids = normalize_asset_ids(
        body.get("asset_ids"),
        "INSTAGRAM_BODY_ASSET_IDS_REQUIRED",
    )

    if body_asset_ids != top_asset_ids:
        raise ValueError(
            "INSTAGRAM_ASSET_IDS_MISMATCH"
        )

    if body.get("published") is not False:
        raise ValueError(
            "INSTAGRAM_PUBLISHED_MUST_BE_FALSE"
        )
    body["published"] = False
    body["asset_ids"] = body_asset_ids
    item["body"] = body
    item["asset_ids"] = top_asset_ids

    if item.get("execute") is not False:
        raise ValueError(
            "INSTAGRAM_EXECUTE_MUST_BE_FALSE"
        )
    item["execute"] = False

    return item


def validate_instagram_request(
    request,
):
    item = validate_publish_request(
        request
    )
    if item["channel"] != "INSTAGRAM":
        raise ValueError(
            "INSTAGRAM_CHANNEL_REQUIRED"
        )

    item = deepcopy(item)
    item["preview_payload"] = (
        validate_instagram_preview(
            item["preview_payload"]
        )
    )
    return item
