# -*- coding: utf-8 -*-
from __future__ import annotations


HEALTH_STATES = (
    "HEALTHY",
    "WATCH",
    "WARNING",
    "CRITICAL",
    "UNKNOWN",
)

VALID_METRIC_STATUSES = (
    "VALID",
    "PARTIAL",
    "UNKNOWN",
    "INVALID",
)

VALID_FRESHNESS_STATES = (
    "FRESH",
    "STALE",
    "EXPIRED",
    "UNKNOWN",
)

VALID_LINEAGE_STATUSES = (
    "VALID",
    "MISSING",
    "BROKEN",
    "MISMATCH",
    "UNKNOWN",
)

VALID_QUALITY_STATES = (
    "VALID",
    "PARTIAL",
    "INVALID",
)


def _normalize(value):
    return str(value or "").strip().upper()


def evaluate_business_health(
    *,
    metric_status,
    freshness,
    lineage_status,
    evidence_exists,
    confidence,
    quality,
):
    metric = _normalize(metric_status)
    freshness_state = _normalize(freshness)
    lineage = _normalize(lineage_status)
    quality_state = _normalize(quality)

    # ---------------------------------------------------------
    # UNKNOWN has highest precedence
    # ---------------------------------------------------------

    if evidence_exists is not True:
        return "UNKNOWN"

    if lineage != "VALID":
        return "UNKNOWN"

    if freshness_state == "UNKNOWN":
        return "UNKNOWN"

    if metric == "UNKNOWN":
        return "UNKNOWN"

    if confidence is None:
        return "UNKNOWN"

    try:
        confidence_value = float(confidence)
    except (TypeError, ValueError):
        return "UNKNOWN"

    # ---------------------------------------------------------
    # CRITICAL
    # ---------------------------------------------------------

    if metric == "INVALID":
        return "CRITICAL"

    if quality_state == "INVALID":
        return "CRITICAL"

    if confidence_value < 0 or confidence_value > 1:
        return "CRITICAL"

    # ---------------------------------------------------------
    # WARNING
    # ---------------------------------------------------------

    if freshness_state == "EXPIRED":
        return "WARNING"

    if confidence_value < 0.50:
        return "WARNING"

    # ---------------------------------------------------------
    # WATCH
    # ---------------------------------------------------------

    if quality_state == "PARTIAL":
        return "WATCH"

    if freshness_state == "STALE":
        return "WATCH"

    if confidence_value < 0.80:
        return "WATCH"

    # ---------------------------------------------------------
    # HEALTHY
    # ---------------------------------------------------------

    if (
        metric == "VALID"
        and freshness_state == "FRESH"
        and lineage == "VALID"
        and quality_state == "VALID"
        and confidence_value >= 0.80
    ):
        return "HEALTHY"

    return "UNKNOWN"
