# -*- coding: utf-8 -*-
from __future__ import annotations

import math
from copy import deepcopy
from datetime import datetime, timezone


AGGREGATOR_VERSION = "EXECUTIVE_KPI_BASIC_AGGREGATOR/v1"

SUPPORTED_AGGREGATION_TYPES = (
    "SUM",
    "COUNT",
    "AVERAGE",
    "LATEST",
)


def _parse_datetime(value):
    if isinstance(value, datetime):
        parsed = value
    else:
        text = str(value or "").strip()

        if not text:
            raise ValueError("AGGREGATION_TIMESTAMP_INVALID")

        try:
            parsed = datetime.fromisoformat(
                text.replace("Z", "+00:00")
            )
        except ValueError:
            raise ValueError("AGGREGATION_TIMESTAMP_INVALID")

    if parsed.tzinfo is None:
        parsed = parsed.replace(
            tzinfo=timezone.utc
        )

    return parsed.astimezone(timezone.utc)


def _normalize_numeric(value):
    if value is None:
        return None

    if isinstance(value, str):
        text = value.strip()

        if text.upper() == "UNKNOWN":
            return None

        try:
            number = float(text)
        except ValueError:
            raise ValueError("AGGREGATION_VALUE_INVALID")
    else:
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValueError("AGGREGATION_VALUE_INVALID")

    if not math.isfinite(number):
        raise ValueError("AGGREGATION_VALUE_INVALID")

    if isinstance(value, int) and not isinstance(value, bool):
        return value

    return number


def aggregate_metric(
    *,
    kpi_id,
    aggregation_type,
    observations,
    window,
    dimension,
):
    aggregation = str(
        aggregation_type or ""
    ).strip().upper()

    if aggregation not in SUPPORTED_AGGREGATION_TYPES:
        raise ValueError(
            "AGGREGATION_TYPE_NOT_SUPPORTED"
        )

    source_observations = deepcopy(
        observations or []
    )
    source_window = deepcopy(
        window or {}
    )

    start = _parse_datetime(
        source_window.get("period_start")
    )
    end = _parse_datetime(
        source_window.get("period_end")
    )

    if start > end:
        raise ValueError("AGGREGATION_WINDOW_INVALID")

    observation_count = len(source_observations)

    if observation_count == 0:
        return {
            "kpi_id": str(kpi_id),
            "aggregation_type": aggregation,
            "value": None,
            "availability": "INSUFFICIENT_DATA",
            "observation_count": 0,
            "included_count": 0,
            "excluded_count": 0,
            "period_start": source_window.get("period_start"),
            "period_end": source_window.get("period_end"),
            "dimension": str(dimension),
            "source_refs": [],
        }

    in_window = []

    for item in source_observations:
        observed_at = _parse_datetime(
            item.get("observed_at")
        )

        if start <= observed_at <= end:
            in_window.append(
                {
                    "item": item,
                    "observed_at": observed_at,
                }
            )

    valid = []

    for entry in in_window:
        item = entry["item"]

        number = _normalize_numeric(
            item.get("metric_value")
        )

        if number is None:
            continue

        valid.append(
            {
                "value": number,
                "observed_at": entry["observed_at"],
                "source_ref": str(
                    item.get("source_ref") or ""
                ).strip(),
            }
        )

    included_count = len(valid)
    excluded_count = (
        observation_count - included_count
    )

    if not valid:
        return {
            "kpi_id": str(kpi_id),
            "aggregation_type": aggregation,
            "value": None,
            "availability": "UNKNOWN",
            "observation_count": observation_count,
            "included_count": 0,
            "excluded_count": excluded_count,
            "period_start": source_window.get("period_start"),
            "period_end": source_window.get("period_end"),
            "dimension": str(dimension),
            "source_refs": [],
        }

    if aggregation == "SUM":
        value = sum(
            entry["value"]
            for entry in valid
        )

    elif aggregation == "COUNT":
        value = len(valid)

    elif aggregation == "AVERAGE":
        value = (
            sum(
                entry["value"]
                for entry in valid
            )
            / len(valid)
        )

    else:
        latest_timestamp = max(
            entry["observed_at"]
            for entry in valid
        )

        latest_entries = [
            entry
            for entry in valid
            if entry["observed_at"] == latest_timestamp
        ]

        latest_values = {
            entry["value"]
            for entry in latest_entries
        }

        if len(latest_values) > 1:
            raise ValueError(
                "AGGREGATION_LATEST_CONFLICT"
            )

        value = latest_entries[0]["value"]

    source_refs = sorted(
        {
            entry["source_ref"]
            for entry in valid
            if entry["source_ref"]
        }
    )

    return {
        "kpi_id": str(kpi_id),
        "aggregation_type": aggregation,
        "value": value,
        "availability": "AVAILABLE",
        "observation_count": observation_count,
        "included_count": included_count,
        "excluded_count": excluded_count,
        "period_start": source_window.get("period_start"),
        "period_end": source_window.get("period_end"),
        "dimension": str(dimension),
        "source_refs": source_refs,
    }
