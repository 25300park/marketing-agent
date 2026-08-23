# -*- coding: utf-8 -*-
from __future__ import annotations

import math
from copy import deepcopy


RATIO_VERSION = "EXECUTIVE_KPI_RATIO/v1"

VALID_AVAILABILITY_STATES = (
    "AVAILABLE",
    "NOT_AVAILABLE",
    "UNKNOWN",
    "INSUFFICIENT_DATA",
)


def _normalize_availability(value):
    normalized = str(value or "").strip().upper()

    if normalized not in VALID_AVAILABILITY_STATES:
        raise ValueError("RATIO_AVAILABILITY_INVALID")

    return normalized


def _normalize_number(value):
    if value is None:
        return None

    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError("RATIO_VALUE_INVALID")

    if not math.isfinite(number):
        raise ValueError("RATIO_VALUE_INVALID")

    if number < 0:
        raise ValueError("RATIO_VALUE_INVALID")

    return number


def _combine_source_refs(
    numerator_source_refs,
    denominator_source_refs,
):
    numerator_refs = deepcopy(
        numerator_source_refs or []
    )

    denominator_refs = deepcopy(
        denominator_source_refs or []
    )

    return sorted(
        {
            str(ref).strip()
            for ref in numerator_refs + denominator_refs
            if str(ref or "").strip()
        }
    )


def calculate_ratio_kpi(
    *,
    kpi_id,
    numerator,
    denominator,
    numerator_availability,
    denominator_availability,
    numerator_source_refs,
    denominator_source_refs,
):
    numerator_state = _normalize_availability(
        numerator_availability
    )

    denominator_state = _normalize_availability(
        denominator_availability
    )

    source_refs = _combine_source_refs(
        numerator_source_refs,
        denominator_source_refs,
    )

    # ---------------------------------------------------------
    # Availability precedence
    # ---------------------------------------------------------

    if (
        numerator_state == "UNKNOWN"
        or denominator_state == "UNKNOWN"
    ):
        return {
            "kpi_id": str(kpi_id),
            "value": None,
            "availability": "UNKNOWN",
            "numerator": numerator,
            "denominator": denominator,
            "source_refs": source_refs,
            "calculation_type": "RATIO",
        }

    if (
        numerator_state == "INSUFFICIENT_DATA"
        or denominator_state == "INSUFFICIENT_DATA"
    ):
        return {
            "kpi_id": str(kpi_id),
            "value": None,
            "availability": "INSUFFICIENT_DATA",
            "numerator": numerator,
            "denominator": denominator,
            "source_refs": source_refs,
            "calculation_type": "RATIO",
        }

    if (
        numerator_state == "NOT_AVAILABLE"
        or denominator_state == "NOT_AVAILABLE"
    ):
        return {
            "kpi_id": str(kpi_id),
            "value": None,
            "availability": "NOT_AVAILABLE",
            "numerator": numerator,
            "denominator": denominator,
            "source_refs": source_refs,
            "calculation_type": "RATIO",
        }

    # ---------------------------------------------------------
    # Missing values
    # ---------------------------------------------------------

    if numerator is None or denominator is None:
        return {
            "kpi_id": str(kpi_id),
            "value": None,
            "availability": "UNKNOWN",
            "numerator": numerator,
            "denominator": denominator,
            "source_refs": source_refs,
            "calculation_type": "RATIO",
        }

    numerator_value = _normalize_number(
        numerator
    )

    denominator_value = _normalize_number(
        denominator
    )

    # ---------------------------------------------------------
    # Zero denominator
    # ---------------------------------------------------------

    if denominator_value == 0:
        return {
            "kpi_id": str(kpi_id),
            "value": None,
            "availability": "NOT_AVAILABLE",
            "numerator": numerator_value,
            "denominator": denominator_value,
            "source_refs": source_refs,
            "calculation_type": "RATIO",
        }

    value = (
        numerator_value
        / denominator_value
    )

    return {
        "kpi_id": str(kpi_id),
        "value": value,
        "availability": "AVAILABLE",
        "numerator": numerator_value,
        "denominator": denominator_value,
        "source_refs": source_refs,
        "calculation_type": "RATIO",
    }
