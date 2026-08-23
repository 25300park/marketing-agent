# -*- coding: utf-8 -*-
from __future__ import annotations

from datetime import datetime, timezone


FRESHNESS_STATES = (
    "FRESH",
    "STALE",
    "EXPIRED",
    "UNKNOWN",
)

FRESH_SECONDS = 24 * 60 * 60
STALE_SECONDS = 7 * 24 * 60 * 60


def _parse_datetime(value):
    if value is None:
        return None

    text = str(value).strip()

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


def _normalize_now(value):
    if isinstance(value, datetime):
        parsed = value

        if parsed.tzinfo is None:
            parsed = parsed.replace(
                tzinfo=timezone.utc
            )

        return parsed.astimezone(timezone.utc)

    parsed = _parse_datetime(value)

    if parsed is None:
        return None

    return parsed


def evaluate_freshness(
    *,
    observed_at,
    now,
    evidence_exists,
    lineage_status,
):
    if evidence_exists is not True:
        return "UNKNOWN"

    lineage = str(
        lineage_status or ""
    ).strip().upper()

    if lineage != "VALID":
        return "UNKNOWN"

    observed = _parse_datetime(observed_at)
    current = _normalize_now(now)

    if observed is None or current is None:
        return "UNKNOWN"

    if observed > current:
        return "UNKNOWN"

    age_seconds = (
        current - observed
    ).total_seconds()

    if age_seconds <= FRESH_SECONDS:
        return "FRESH"

    if age_seconds <= STALE_SECONDS:
        return "STALE"

    return "EXPIRED"
