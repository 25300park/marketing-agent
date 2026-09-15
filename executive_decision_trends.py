# -*- coding: utf-8 -*-
"""Phase 8-3 deterministic executive decision trend analysis."""

from src.foundations.executive_decision_contracts import TREND_STATES


def _normalize_points(points):
    values = []
    for value in list(points or []):
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("trend_point_invalid")
        values.append(value)
    return values


def evaluate_decision_trend(
    points,
    *,
    lineage_status,
    freshness_state,
):
    values = _normalize_points(points)
    lineage = str(lineage_status or "UNKNOWN").strip().upper()
    freshness = str(freshness_state or "UNKNOWN").strip().upper()

    if lineage != "VALID":
        state = "UNKNOWN"
        delta = None
    elif len(values) < 2:
        state = "INCOMPLETE"
        delta = None
    else:
        delta = values[-1] - values[0]
        diffs = [
            values[i] - values[i - 1]
            for i in range(1, len(values))
        ]

        has_positive = any(x > 0 for x in diffs)
        has_negative = any(x < 0 for x in diffs)

        if has_positive and has_negative:
            # Small oscillations are treated as stable; material reversals are volatile.
            span = max(values) - min(values)
            baseline = max(abs(values[0]), 1)
            state = "VOLATILE" if (span / baseline) >= 0.10 else "STABLE"
        elif all(x == 0 for x in diffs):
            state = "STABLE"
        elif delta > 0:
            state = "IMPROVING"
        elif delta < 0:
            state = "DECLINING"
        else:
            state = "STABLE"

    if state not in TREND_STATES:
        raise AssertionError("trend_state_contract_violation")

    return {
        "state": state,
        "point_count": len(values),
        "first_value": values[0] if values else None,
        "last_value": values[-1] if values else None,
        "delta": delta,
        "lineage_status": lineage,
        "freshness_state": freshness,
    }
