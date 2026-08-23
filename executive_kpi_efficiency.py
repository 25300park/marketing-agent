# -*- coding: utf-8 -*-
from __future__ import annotations

import math
from copy import deepcopy


EFFICIENCY_VERSION = "EXECUTIVE_KPI_EFFICIENCY/v1"

VALID_AVAILABILITY_STATES = (
    "AVAILABLE",
    "NOT_AVAILABLE",
    "UNKNOWN",
    "INSUFFICIENT_DATA",
)

SUPPORTED_EFFICIENCY_KPIS = (
    "cpl",
    "cpql",
    "cpa",
)


def _normalize_availability(value):
    normalized = str(value or "").strip().upper()

    if normalized not in VALID_AVAILABILITY_STATES:
        raise ValueError("EFFICIENCY_AVAILABILITY_INVALID")

    return normalized


def _normalize_number(value):
    if value is None:
        return None

    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError("EFFICIENCY_VALUE_INVALID")

    if not math.isfinite(number):
        raise ValueError("EFFICIENCY_VALUE_INVALID")

    if number < 0:
        raise ValueError("EFFICIENCY_VALUE_INVALID")

    return number


def _normalize_currency(value):
    currency = str(value or "").strip().upper()

    if not currency:
        raise ValueError("EFFICIENCY_CURRENCY_REQUIRED")

    return currency


def _combine_source_refs(
    spend_source_refs,
    outcome_source_refs,
):
    spend_refs = deepcopy(
        spend_source_refs or []
    )

    outcome_refs = deepcopy(
        outcome_source_refs or []
    )

    return sorted(
        {
            str(ref).strip()
            for ref in spend_refs + outcome_refs
            if str(ref or "").strip()
        }
    )


def _result(
    *,
    kpi_id,
    value,
    availability,
    spend,
    outcome_count,
    currency,
    source_refs,
    calculation_type,
):
    return {
        "kpi_id": str(kpi_id),
        "value": value,
        "availability": availability,
        "spend": spend,
        "outcome_count": outcome_count,
        "currency": currency,
        "source_refs": source_refs,
        "calculation_type": calculation_type,
    }


def calculate_efficiency_kpi(
    *,
    kpi_id,
    spend,
    outcome_count,
    spend_availability,
    outcome_availability,
    spend_source_refs,
    outcome_source_refs,
    currency,
):
    normalized_kpi = str(
        kpi_id or ""
    ).strip().lower()

    if normalized_kpi not in SUPPORTED_EFFICIENCY_KPIS:
        raise ValueError("EFFICIENCY_KPI_NOT_SUPPORTED")

    spend_state = _normalize_availability(
        spend_availability
    )

    outcome_state = _normalize_availability(
        outcome_availability
    )

    normalized_currency = _normalize_currency(
        currency
    )

    source_refs = _combine_source_refs(
        spend_source_refs,
        outcome_source_refs,
    )

    calculation_type = normalized_kpi.upper()

    # ---------------------------------------------------------
    # Availability precedence
    # ---------------------------------------------------------

    if (
        spend_state == "UNKNOWN"
        or outcome_state == "UNKNOWN"
    ):
        return _result(
            kpi_id=normalized_kpi,
            value=None,
            availability="UNKNOWN",
            spend=spend,
            outcome_count=outcome_count,
            currency=normalized_currency,
            source_refs=source_refs,
            calculation_type=calculation_type,
        )

    if (
        spend_state == "INSUFFICIENT_DATA"
        or outcome_state == "INSUFFICIENT_DATA"
    ):
        return _result(
            kpi_id=normalized_kpi,
            value=None,
            availability="INSUFFICIENT_DATA",
            spend=spend,
            outcome_count=outcome_count,
            currency=normalized_currency,
            source_refs=source_refs,
            calculation_type=calculation_type,
        )

    if (
        spend_state == "NOT_AVAILABLE"
        or outcome_state == "NOT_AVAILABLE"
    ):
        return _result(
            kpi_id=normalized_kpi,
            value=None,
            availability="NOT_AVAILABLE",
            spend=spend,
            outcome_count=outcome_count,
            currency=normalized_currency,
            source_refs=source_refs,
            calculation_type=calculation_type,
        )

    # ---------------------------------------------------------
    # Missing values
    # ---------------------------------------------------------

    if spend is None or outcome_count is None:
        return _result(
            kpi_id=normalized_kpi,
            value=None,
            availability="UNKNOWN",
            spend=spend,
            outcome_count=outcome_count,
            currency=normalized_currency,
            source_refs=source_refs,
            calculation_type=calculation_type,
        )

    spend_value = _normalize_number(spend)
    outcome_value = _normalize_number(outcome_count)

    # ---------------------------------------------------------
    # Zero outcome denominator
    # ---------------------------------------------------------

    if outcome_value == 0:
        return _result(
            kpi_id=normalized_kpi,
            value=None,
            availability="NOT_AVAILABLE",
            spend=spend_value,
            outcome_count=outcome_value,
            currency=normalized_currency,
            source_refs=source_refs,
            calculation_type=calculation_type,
        )

    value = spend_value / outcome_value

    return _result(
        kpi_id=normalized_kpi,
        value=value,
        availability="AVAILABLE",
        spend=spend_value,
        outcome_count=outcome_value,
        currency=normalized_currency,
        source_refs=source_refs,
        calculation_type=calculation_type,
    )
