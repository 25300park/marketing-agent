# -*- coding: utf-8 -*-
from __future__ import annotations

from calendar import monthrange
from datetime import datetime, timedelta, timezone


WINDOW_VERSION = "EXECUTIVE_KPI_WINDOW/v1"

PERIOD_TYPES = (
    "DAILY",
    "WEEKLY",
    "MONTHLY",
    "CUSTOM",
)


def _normalize_period_type(value):
    normalized = str(value or "").strip().upper()

    if normalized not in PERIOD_TYPES:
        raise ValueError("WINDOW_PERIOD_TYPE_INVALID")

    return normalized


def _parse_datetime(value):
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
            raise ValueError("WINDOW_TIMESTAMP_INVALID")

    if parsed.tzinfo is None:
        parsed = parsed.replace(
            tzinfo=timezone.utc
        )

    return parsed.astimezone(timezone.utc)


def _iso(value):
    return value.astimezone(
        timezone.utc
    ).isoformat()


def build_aggregation_window(
    *,
    period_type,
    reference_time,
    period_start=None,
    period_end=None,
):
    period = _normalize_period_type(period_type)

    if reference_time is None or str(reference_time).strip() == "":
        raise ValueError(
            "WINDOW_REFERENCE_TIME_REQUIRED"
        )

    reference = _parse_datetime(reference_time)

    if reference is None:
        raise ValueError(
            "WINDOW_REFERENCE_TIME_REQUIRED"
        )

    if period == "CUSTOM":
        if period_start is None or period_end is None:
            raise ValueError(
                "WINDOW_CUSTOM_RANGE_REQUIRED"
            )

        start = _parse_datetime(period_start)
        end = _parse_datetime(period_end)

        if start is None or end is None:
            raise ValueError(
                "WINDOW_CUSTOM_RANGE_REQUIRED"
            )

        if start > end:
            raise ValueError(
                "WINDOW_RANGE_INVALID"
            )

    elif period == "DAILY":
        start = reference.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )

        end = reference.replace(
            hour=23,
            minute=59,
            second=59,
            microsecond=999999,
        )

    elif period == "WEEKLY":
        start = (
            reference
            - timedelta(days=reference.weekday())
        ).replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )

        end = (
            start
            + timedelta(days=6)
        ).replace(
            hour=23,
            minute=59,
            second=59,
            microsecond=999999,
        )

    else:
        start = reference.replace(
            day=1,
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )

        last_day = monthrange(
            reference.year,
            reference.month,
        )[1]

        end = reference.replace(
            day=last_day,
            hour=23,
            minute=59,
            second=59,
            microsecond=999999,
        )

    duration_seconds = (
        end - start
    ).total_seconds()

    return {
        "period_type": period,
        "period_start": _iso(start),
        "period_end": _iso(end),
        "timezone": "UTC",
        "duration_seconds": duration_seconds,
    }
