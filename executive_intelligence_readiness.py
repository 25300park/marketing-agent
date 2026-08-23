# -*- coding: utf-8 -*-
from __future__ import annotations

from datetime import datetime, timezone


READINESS_STATES = (
    "READY",
    "DEGRADED",
    "BLOCKED",
    "STALE",
    "UNKNOWN",
    "INCOMPLETE",
)

AUTHORITY_STATES = (
    "VALID",
    "RESTRICTED",
    "MISSING",
    "UNKNOWN",
)


def _normalize(value):
    return str(value or "").strip().upper()


def _normalize_time(value):
    if isinstance(value, datetime):
        current = value

        if current.tzinfo is None:
            current = current.replace(
                tzinfo=timezone.utc
            )

        return current.astimezone(
            timezone.utc
        ).isoformat()

    if value is None:
        return datetime.now(
            timezone.utc
        ).isoformat()

    text = str(value).strip()

    if not text:
        return datetime.now(
            timezone.utc
        ).isoformat()

    return text


def evaluate_executive_readiness(
    *,
    kpi_available,
    health,
    freshness,
    evidence_exists,
    lineage_status,
    authority_status,
    evaluated_at=None,
):
    health_state = _normalize(health)
    freshness_state = _normalize(freshness)
    lineage = _normalize(lineage_status)
    authority = _normalize(authority_status)

    timestamp = _normalize_time(
        evaluated_at
    )

    # ---------------------------------------------------------
    # BLOCKED
    # Highest precedence
    # ---------------------------------------------------------

    if health_state == "CRITICAL":
        return {
            "readiness": "BLOCKED",
            "reason": "BLOCKED_HEALTH_CRITICAL",
            "evaluated_at": timestamp,
        }

    if authority == "MISSING":
        return {
            "readiness": "BLOCKED",
            "reason": "BLOCKED_AUTHORITY_MISSING",
            "evaluated_at": timestamp,
        }

    if authority == "UNKNOWN":
        return {
            "readiness": "BLOCKED",
            "reason": "BLOCKED_AUTHORITY_UNKNOWN",
            "evaluated_at": timestamp,
        }

    if lineage == "MISMATCH":
        return {
            "readiness": "BLOCKED",
            "reason": "BLOCKED_LINEAGE_MISMATCH",
            "evaluated_at": timestamp,
        }

    # ---------------------------------------------------------
    # STALE
    # ---------------------------------------------------------

    if freshness_state == "EXPIRED":
        return {
            "readiness": "STALE",
            "reason": "STALE_EVIDENCE_EXPIRED",
            "evaluated_at": timestamp,
        }

    # ---------------------------------------------------------
    # UNKNOWN
    # ---------------------------------------------------------

    if health_state == "UNKNOWN":
        return {
            "readiness": "UNKNOWN",
            "reason": "UNKNOWN_HEALTH",
            "evaluated_at": timestamp,
        }

    if freshness_state == "UNKNOWN":
        return {
            "readiness": "UNKNOWN",
            "reason": "UNKNOWN_FRESHNESS",
            "evaluated_at": timestamp,
        }

    if lineage in (
        "UNKNOWN",
        "BROKEN",
        "MISSING",
    ):
        return {
            "readiness": "UNKNOWN",
            "reason": "UNKNOWN_LINEAGE",
            "evaluated_at": timestamp,
        }

    # ---------------------------------------------------------
    # INCOMPLETE
    # ---------------------------------------------------------

    if kpi_available is not True:
        return {
            "readiness": "INCOMPLETE",
            "reason": "INCOMPLETE_KPI",
            "evaluated_at": timestamp,
        }

    if evidence_exists is not True:
        return {
            "readiness": "INCOMPLETE",
            "reason": "INCOMPLETE_EVIDENCE",
            "evaluated_at": timestamp,
        }

    # ---------------------------------------------------------
    # DEGRADED
    # ---------------------------------------------------------

    if health_state == "WARNING":
        return {
            "readiness": "DEGRADED",
            "reason": "DEGRADED_HEALTH_WARNING",
            "evaluated_at": timestamp,
        }

    if health_state == "WATCH":
        return {
            "readiness": "DEGRADED",
            "reason": "DEGRADED_HEALTH_WATCH",
            "evaluated_at": timestamp,
        }

    if freshness_state == "STALE":
        return {
            "readiness": "DEGRADED",
            "reason": "DEGRADED_FRESHNESS_STALE",
            "evaluated_at": timestamp,
        }

    if authority == "RESTRICTED":
        return {
            "readiness": "DEGRADED",
            "reason": "DEGRADED_AUTHORITY_RESTRICTED",
            "evaluated_at": timestamp,
        }

    # ---------------------------------------------------------
    # READY
    # ---------------------------------------------------------

    if (
        kpi_available is True
        and health_state == "HEALTHY"
        and freshness_state == "FRESH"
        and evidence_exists is True
        and lineage == "VALID"
        and authority == "VALID"
    ):
        return {
            "readiness": "READY",
            "reason": "READY_WITH_VALID_EXECUTIVE_DATA",
            "evaluated_at": timestamp,
        }

    return {
        "readiness": "UNKNOWN",
        "reason": "UNKNOWN_READINESS",
        "evaluated_at": timestamp,
    }
