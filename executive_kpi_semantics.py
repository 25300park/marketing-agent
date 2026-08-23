# -*- coding: utf-8 -*-
from __future__ import annotations

import math
from copy import deepcopy


SEMANTICS_VERSION = "EXECUTIVE_KPI_SEMANTICS/v1"

AVAILABILITY_STATES = (
    "AVAILABLE",
    "NOT_AVAILABLE",
    "UNKNOWN",
    "INSUFFICIENT_DATA",
)

VALUE_CLASSES = (
    "VALID_ZERO",
    "VALID_VALUE",
    "MISSING",
    "UNKNOWN",
)

_AVAILABILITY_PRECEDENCE = {
    "AVAILABLE": 0,
    "NOT_AVAILABLE": 1,
    "INSUFFICIENT_DATA": 2,
    "UNKNOWN": 3,
}


def normalize_availability(value):
    normalized = str(value or "").strip().upper()

    if normalized not in AVAILABILITY_STATES:
        raise ValueError("SEMANTIC_AVAILABILITY_INVALID")

    return normalized


def resolve_availability(values):
    source_values = deepcopy(values or [])

    if not source_values:
        return "UNKNOWN"

    normalized = [
        normalize_availability(value)
        for value in source_values
    ]

    return max(
        normalized,
        key=lambda value: _AVAILABILITY_PRECEDENCE[value],
    )


def classify_metric_value(value):
    if value is None:
        return "MISSING"

    if isinstance(value, str):
        normalized = value.strip().upper()

        if normalized == "UNKNOWN":
            return "UNKNOWN"

        raise ValueError("SEMANTIC_VALUE_INVALID")

    if isinstance(value, bool):
        raise ValueError("SEMANTIC_VALUE_INVALID")

    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError("SEMANTIC_VALUE_INVALID")

    if not math.isfinite(number):
        raise ValueError("SEMANTIC_VALUE_INVALID")

    if number == 0:
        return "VALID_ZERO"

    return "VALID_VALUE"


def preserve_missing_semantics(value):
    classification = classify_metric_value(value)

    if classification == "MISSING":
        return None

    if classification == "UNKNOWN":
        return "UNKNOWN"

    return value
