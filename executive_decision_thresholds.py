# -*- coding: utf-8 -*-
"""Phase 8-3 version-bound policy threshold evaluation.

Thresholds are consumed as policy-authored inputs. This module does not author,
persist, mutate, or silently default decision thresholds.
"""

_ALLOWED_COMPARISONS = {"LT", "LTE", "GT", "GTE", "EQ", "NE"}


def _compare(value, threshold, comparison):
    if comparison == "LT":
        return value < threshold
    if comparison == "LTE":
        return value <= threshold
    if comparison == "GT":
        return value > threshold
    if comparison == "GTE":
        return value >= threshold
    if comparison == "EQ":
        return value == threshold
    if comparison == "NE":
        return value != threshold
    raise ValueError("threshold_comparison_invalid")


def evaluate_threshold(value, threshold_record):
    if threshold_record is None:
        return {
            "state": "UNKNOWN",
            "threshold_id": None,
            "threshold_type": None,
            "scope": None,
            "threshold_value": None,
            "comparison": None,
            "policy_version": None,
            "effective_from": None,
            "effective_to": None,
            "observed_value": value,
        }

    record = dict(threshold_record)
    comparison = str(record.get("comparison") or "").strip().upper()
    if comparison not in _ALLOWED_COMPARISONS:
        raise ValueError("threshold_comparison_invalid")

    threshold_value = record.get("value")
    policy_version = record.get("policy_version")

    if threshold_value is None or not policy_version:
        state = "UNKNOWN"
    elif value is None:
        state = "INCOMPLETE"
    else:
        try:
            triggered = _compare(value, threshold_value, comparison)
        except TypeError as exc:
            raise ValueError("threshold_value_type_invalid") from exc
        state = "TRIGGERED" if triggered else "NOT_TRIGGERED"

    return {
        "state": state,
        "threshold_id": record.get("threshold_id"),
        "threshold_type": record.get("threshold_type"),
        "scope": record.get("scope"),
        "threshold_value": threshold_value,
        "comparison": comparison,
        "policy_version": policy_version,
        "effective_from": record.get("effective_from"),
        "effective_to": record.get("effective_to"),
        "observed_value": value,
    }
