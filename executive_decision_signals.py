# -*- coding: utf-8 -*-
"""Phase 8-3 deterministic executive decision signal extraction."""

from src.foundations.executive_decision_contracts import SCOPE_TYPES, validate_enum


def _normalize_number(value):
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("numeric_value_invalid")
    if isinstance(value, (int, float)):
        return value
    raise ValueError("numeric_value_invalid")


def build_decision_signal(
    *,
    signal_id,
    signal_type,
    scope_type,
    scope_id,
    value,
    baseline_value,
    source_refs,
    freshness,
    confidence,
    observed_at,
):
    normalized_scope = validate_enum(
        scope_type,
        SCOPE_TYPES,
        field_name="scope_type",
    )

    current = _normalize_number(value)
    baseline = _normalize_number(baseline_value)
    refs = list(source_refs or [])

    if current is None:
        state = "UNKNOWN"
        delta = None
    elif baseline is None or not refs:
        state = "INCOMPLETE"
        delta = None
    else:
        delta = current - baseline
        if delta > 0:
            state = "POSITIVE"
        elif delta < 0:
            state = "NEGATIVE"
        else:
            state = "NEUTRAL"

    return {
        "signal_id": str(signal_id),
        "signal_type": str(signal_type).strip().upper(),
        "scope_type": normalized_scope,
        "scope_id": str(scope_id),
        "state": state,
        "value": current,
        "baseline_value": baseline,
        "delta": delta,
        "source_refs": list(refs),
        "freshness": str(freshness or "UNKNOWN").strip().upper(),
        "confidence": float(confidence) if confidence is not None else None,
        "observed_at": str(observed_at),
    }
