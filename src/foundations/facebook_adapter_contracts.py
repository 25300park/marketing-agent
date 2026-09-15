# -*- coding: utf-8 -*-
"""Strict Facebook feed preview contract for Phase 3-E.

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


def validate_facebook_preview(
    preview,
):
    if not isinstance(preview, dict):
        raise ValueError(
            "FACEBOOK_PREVIEW_INVALID"
        )

    item = deepcopy(preview)

    if str(
        item.get("adapter", "")
    ).strip().upper() != "META_FACEBOOK":
        raise ValueError(
            "FACEBOOK_ADAPTER_INVALID"
        )

    item["target_ref"] = _required_text(
        item.get("target_ref"),
        "FACEBOOK_TARGET_REQUIRED",
    )

    if str(
        item.get("method", "")
    ).strip().upper() != "POST":
        raise ValueError(
            "FACEBOOK_METHOD_INVALID"
        )
    item["method"] = "POST"

    if str(
        item.get("resource", "")
    ).strip() != "/{page-id}/feed":
        raise ValueError(
            "FACEBOOK_RESOURCE_INVALID"
        )
    item["resource"] = "/{page-id}/feed"

    body = item.get("body")
    if not isinstance(body, dict):
        raise ValueError(
            "FACEBOOK_BODY_INVALID"
        )
    body = deepcopy(body)

    body["message"] = _required_text(
        body.get("message"),
        "FACEBOOK_MESSAGE_REQUIRED",
    )

    if body.get("published") is not False:
        raise ValueError(
            "FACEBOOK_PUBLISHED_MUST_BE_FALSE"
        )
    body["published"] = False
    item["body"] = body

    asset_ids = item.get("asset_ids")
    if not isinstance(asset_ids, list):
        raise ValueError(
            "FACEBOOK_ASSET_IDS_INVALID"
        )
    item["asset_ids"] = [
        str(value).strip()
        for value in asset_ids
        if str(value).strip()
    ]

    if item.get("execute") is not False:
        raise ValueError(
            "FACEBOOK_EXECUTE_MUST_BE_FALSE"
        )
    item["execute"] = False

    return item


def validate_facebook_request(
    request,
):
    item = validate_publish_request(
        request
    )
    if item["channel"] != "FACEBOOK":
        raise ValueError(
            "FACEBOOK_CHANNEL_REQUIRED"
        )

    item = deepcopy(item)
    item["preview_payload"] = (
        validate_facebook_preview(
            item["preview_payload"]
        )
    )
    return item
