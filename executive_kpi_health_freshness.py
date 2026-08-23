# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone


HEALTH_FRESHNESS_VERSION = "EXECUTIVE_KPI_HEALTH_FRESHNESS/v1"

FRESHNESS_STATES = (
    "FRESH",
    "STALE",
    "EXPIRED",
    "UNKNOWN",
)

HEALTH_STATES = (
    "HEALTHY",
    "WATCH",
    "WARNING",
    "CRITICAL",
    "UNKNOWN",
)


FRESHNESS_FRESH_SECONDS = 24 * 60 * 60
FRESHNESS_STALE_SECONDS = 7 * 24 * 60 * 60


def _parse_datetime(value):
    if value is None:
        return None

    if isinstance(value, datetime):
        parsed = value
    else:
        text = str(value or "").strip()

        if not text:
            return None

        try:
            parsed = datetime.fromisoformat(
                text.replace("Z", "+00:00")
            )
        except ValueError:
            return None

    if parsed.tzinfo is None:
        parsed = parsed.replace(
            tzinfo=timezone.utc
        )

    return parsed.astimezone(timezone.utc)


def _evaluate_freshness(
    *,
    observed_at,
    evaluated_at,
    evidence_present,
    lineage_status,
):
    if evidence_present is not True:
        return "UNKNOWN"

    if str(lineage_status or "").strip().upper() != "VALID":
        return "UNKNOWN"

    observed = _parse_datetime(observed_at)
    evaluated = _parse_datetime(evaluated_at)

    if observed is None or evaluated is None:
        return "UNKNOWN"

    if observed > evaluated:
        return "UNKNOWN"

    age_seconds = (
        evaluated - observed
    ).total_seconds()

    if age_seconds <= FRESHNESS_FRESH_SECONDS:
        return "FRESH"

    if age_seconds <= FRESHNESS_STALE_SECONDS:
        return "STALE"

    return "EXPIRED"


def _evaluate_health(
    *,
    snapshot,
    freshness,
    evidence_present,
    lineage_status,
    quality,
    confidence,
):
    if snapshot.get("value") is None:
        return "UNKNOWN"

    if evidence_present is not True:
        return "UNKNOWN"

    if str(lineage_status or "").strip().upper() != "VALID":
        return "UNKNOWN"

    if freshness == "UNKNOWN":
        return "UNKNOWN"

    normalized_quality = str(
        quality or ""
    ).strip().upper()

    try:
        confidence_value = float(confidence)
    except (TypeError, ValueError):
        return "UNKNOWN"

    if confidence_value < 0 or confidence_value > 1:
        return "UNKNOWN"

    if normalized_quality == "INVALID":
        return "CRITICAL"

    if confidence_value < 0.50:
        return "WARNING"

    if freshness == "EXPIRED":
        return "WARNING"

    if normalized_quality == "PARTIAL":
        return "WATCH"

    if confidence_value < 0.80:
        return "WATCH"

    if normalized_quality == "VALID":
        return "HEALTHY"

    return "UNKNOWN"


def enrich_kpi_health_freshness(
    *,
    snapshot,
    observed_at,
    evaluated_at,
    evidence_present,
    lineage_status,
    quality,
    confidence,
):
    source_snapshot = deepcopy(snapshot or {})

    freshness = _evaluate_freshness(
        observed_at=observed_at,
        evaluated_at=evaluated_at,
        evidence_present=evidence_present,
        lineage_status=lineage_status,
    )

    health_state = _evaluate_health(
        snapshot=source_snapshot,
        freshness=freshness,
        evidence_present=evidence_present,
        lineage_status=lineage_status,
        quality=quality,
        confidence=confidence,
    )

    return {
        "snapshot_id": source_snapshot.get(
            "snapshot_id"
        ),
        "kpi_id": source_snapshot.get(
            "kpi_id"
        ),
        "value": source_snapshot.get(
            "value"
        ),
        "availability": source_snapshot.get(
            "availability"
        ),
        "freshness": freshness,
        "health_state": health_state,
        "evaluated_at": str(
            evaluated_at or ""
        ).strip(),
        "lineage_status": str(
            lineage_status or ""
        ).strip().upper(),
        "evidence_fingerprint": source_snapshot.get(
            "evidence_fingerprint"
        ),
        "source_refs": deepcopy(
            source_snapshot.get(
                "source_refs",
                [],
            )
        ),
    }
