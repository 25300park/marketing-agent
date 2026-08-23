# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone


DIMENSION_VERSION = "EXECUTIVE_KPI_DIMENSIONS/v1"

KPI_DIMENSIONS = (
    "GLOBAL",
    "CAMPAIGN",
    "CHANNEL",
    "CONTENT",
    "PROVIDER",
)

SUPPORTED_AGGREGATION_TYPES = (
    "SUM",
    "COUNT",
    "AVERAGE",
    "LATEST",
)


def _normalize_dimension(value):
    normalized = str(value or "").strip().upper()

    if normalized not in KPI_DIMENSIONS:
        raise ValueError("DIMENSION_INVALID")

    return normalized


def _normalize_key(dimension, value):
    if dimension == "GLOBAL":
        return "GLOBAL"

    key = str(value or "").strip()

    if not key:
        raise ValueError("DIMENSION_KEY_REQUIRED")

    return key


def _parse_datetime(value):
    text = str(value or "").strip()

    if not text:
        raise ValueError("DIMENSION_TIMESTAMP_INVALID")

    try:
        parsed = datetime.fromisoformat(
            text.replace("Z", "+00:00")
        )
    except ValueError:
        raise ValueError("DIMENSION_TIMESTAMP_INVALID")

    if parsed.tzinfo is None:
        parsed = parsed.replace(
            tzinfo=timezone.utc
        )

    return parsed.astimezone(timezone.utc)


def aggregate_dimension_kpi(
    *,
    kpi_id,
    dimension,
    dimension_key,
    aggregation_type,
    results,
):
    normalized_dimension = _normalize_dimension(
        dimension
    )

    normalized_key = _normalize_key(
        normalized_dimension,
        dimension_key,
    )

    aggregation = str(
        aggregation_type or ""
    ).strip().upper()

    if aggregation not in SUPPORTED_AGGREGATION_TYPES:
        raise ValueError(
            "DIMENSION_AGGREGATION_TYPE_NOT_SUPPORTED"
        )

    source_results = deepcopy(
        results or []
    )

    for item in source_results:
        item_dimension = _normalize_dimension(
            item.get("dimension")
        )

        item_key = _normalize_key(
            item_dimension,
            item.get("dimension_key"),
        )

        if (
            item_dimension != normalized_dimension
            or item_key != normalized_key
        ):
            raise ValueError(
                "DIMENSION_MISMATCH"
            )

    source_refs = sorted(
        {
            str(ref).strip()
            for item in source_results
            for ref in item.get("source_refs", [])
            if str(ref or "").strip()
        }
    )

    period_starts = [
        item.get("period_start")
        for item in source_results
        if item.get("period_start")
    ]

    period_ends = [
        item.get("period_end")
        for item in source_results
        if item.get("period_end")
    ]

    period_start = (
        min(period_starts)
        if period_starts
        else None
    )

    period_end = (
        max(period_ends)
        if period_ends
        else None
    )

    if not source_results:
        return {
            "kpi_id": str(kpi_id),
            "dimension": normalized_dimension,
            "dimension_key": normalized_key,
            "value": None,
            "availability": "INSUFFICIENT_DATA",
            "aggregation_type": aggregation,
            "period_start": period_start,
            "period_end": period_end,
            "source_refs": source_refs,
            "member_count": 0,
        }

    states = [
        str(
            item.get("availability") or ""
        ).strip().upper()
        for item in source_results
    ]

    if "UNKNOWN" in states:
        return {
            "kpi_id": str(kpi_id),
            "dimension": normalized_dimension,
            "dimension_key": normalized_key,
            "value": None,
            "availability": "UNKNOWN",
            "aggregation_type": aggregation,
            "period_start": period_start,
            "period_end": period_end,
            "source_refs": source_refs,
            "member_count": len(source_results),
        }

    if "INSUFFICIENT_DATA" in states:
        return {
            "kpi_id": str(kpi_id),
            "dimension": normalized_dimension,
            "dimension_key": normalized_key,
            "value": None,
            "availability": "INSUFFICIENT_DATA",
            "aggregation_type": aggregation,
            "period_start": period_start,
            "period_end": period_end,
            "source_refs": source_refs,
            "member_count": len(source_results),
        }

    if all(
        state == "NOT_AVAILABLE"
        for state in states
    ):
        return {
            "kpi_id": str(kpi_id),
            "dimension": normalized_dimension,
            "dimension_key": normalized_key,
            "value": None,
            "availability": "NOT_AVAILABLE",
            "aggregation_type": aggregation,
            "period_start": period_start,
            "period_end": period_end,
            "source_refs": source_refs,
            "member_count": len(source_results),
        }

    available = [
        item
        for item in source_results
        if str(
            item.get("availability") or ""
        ).strip().upper() == "AVAILABLE"
    ]

    if not available:
        return {
            "kpi_id": str(kpi_id),
            "dimension": normalized_dimension,
            "dimension_key": normalized_key,
            "value": None,
            "availability": "NOT_AVAILABLE",
            "aggregation_type": aggregation,
            "period_start": period_start,
            "period_end": period_end,
            "source_refs": source_refs,
            "member_count": len(source_results),
        }

    values = [
        item.get("value")
        for item in available
    ]

    if aggregation == "SUM":
        value = sum(values)

    elif aggregation == "COUNT":
        value = len(values)

    elif aggregation == "AVERAGE":
        value = sum(values) / len(values)

    else:
        dated = [
            (
                _parse_datetime(
                    item.get("observed_at")
                ),
                item.get("value"),
            )
            for item in available
        ]

        latest_time = max(
            item[0]
            for item in dated
        )

        latest_values = {
            item[1]
            for item in dated
            if item[0] == latest_time
        }

        if len(latest_values) > 1:
            raise ValueError(
                "DIMENSION_LATEST_CONFLICT"
            )

        value = next(
            iter(latest_values)
        )

    return {
        "kpi_id": str(kpi_id),
        "dimension": normalized_dimension,
        "dimension_key": normalized_key,
        "value": value,
        "availability": "AVAILABLE",
        "aggregation_type": aggregation,
        "period_start": period_start,
        "period_end": period_end,
        "source_refs": source_refs,
        "member_count": len(source_results),
    }
