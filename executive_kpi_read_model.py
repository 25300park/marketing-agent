# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy


READ_MODEL_VERSION = "EXECUTIVE_KPI_READ_MODEL/v1"


def _normalize(value):
    return str(value or "").strip().upper()


def _matches(item, filters):
    if not filters:
        return True

    for key, expected in filters.items():
        actual = item.get(key)

        if key in (
            "dimension",
            "availability",
            "health_state",
            "freshness",
        ):
            if _normalize(actual) != _normalize(expected):
                return False
        else:
            if str(actual) != str(expected):
                return False

    return True


def _sort_key(item):
    return (
        str(item.get("dimension") or ""),
        str(item.get("dimension_key") or ""),
        str(item.get("kpi_id") or ""),
        str(item.get("period_start") or ""),
        str(item.get("snapshot_id") or ""),
    )


def _build_summary(items):
    summary = {
        "total_kpis": len(items),

        "available_kpis": 0,
        "unknown_kpis": 0,
        "not_available_kpis": 0,
        "insufficient_kpis": 0,

        "healthy_kpis": 0,
        "watch_kpis": 0,
        "warning_kpis": 0,
        "critical_kpis": 0,
        "unknown_health_kpis": 0,

        "fresh_kpis": 0,
        "stale_kpis": 0,
        "expired_kpis": 0,
        "unknown_freshness_kpis": 0,
    }

    for item in items:
        availability = _normalize(
            item.get("availability")
        )

        if availability == "AVAILABLE":
            summary["available_kpis"] += 1
        elif availability == "UNKNOWN":
            summary["unknown_kpis"] += 1
        elif availability == "NOT_AVAILABLE":
            summary["not_available_kpis"] += 1
        elif availability == "INSUFFICIENT_DATA":
            summary["insufficient_kpis"] += 1

        health = _normalize(
            item.get("health_state")
        )

        if health == "HEALTHY":
            summary["healthy_kpis"] += 1
        elif health == "WATCH":
            summary["watch_kpis"] += 1
        elif health == "WARNING":
            summary["warning_kpis"] += 1
        elif health == "CRITICAL":
            summary["critical_kpis"] += 1
        else:
            summary["unknown_health_kpis"] += 1

        freshness = _normalize(
            item.get("freshness")
        )

        if freshness == "FRESH":
            summary["fresh_kpis"] += 1
        elif freshness == "STALE":
            summary["stale_kpis"] += 1
        elif freshness == "EXPIRED":
            summary["expired_kpis"] += 1
        else:
            summary["unknown_freshness_kpis"] += 1

    return summary


def build_executive_kpi_read_model(
    items,
    filters=None,
):
    source_items = deepcopy(items or [])
    source_filters = deepcopy(filters or {})

    projected = [
        deepcopy(item)
        for item in source_items
        if _matches(item, source_filters)
    ]

    projected.sort(
        key=_sort_key
    )

    return {
        "items": projected,
        "summary": _build_summary(projected),
    }
