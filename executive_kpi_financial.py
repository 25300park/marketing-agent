# -*- coding: utf-8 -*-
from __future__ import annotations

import math
from copy import deepcopy


FINANCIAL_VERSION = "EXECUTIVE_KPI_FINANCIAL/v1"

VALID_AVAILABILITY_STATES = (
    "AVAILABLE",
    "NOT_AVAILABLE",
    "UNKNOWN",
    "INSUFFICIENT_DATA",
)

SUPPORTED_FINANCIAL_KPIS = (
    "roas",
    "marketing_roi",
)


def _normalize_availability(value):
    normalized = str(value or "").strip().upper()

    if normalized not in VALID_AVAILABILITY_STATES:
        raise ValueError("FINANCIAL_AVAILABILITY_INVALID")

    return normalized


def _normalize_number(value):
    if value is None:
        return None

    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError("FINANCIAL_VALUE_INVALID")

    if not math.isfinite(number):
        raise ValueError("FINANCIAL_VALUE_INVALID")

    if number < 0:
        raise ValueError("FINANCIAL_VALUE_INVALID")

    return number


def _normalize_currency(value):
    currency = str(value or "").strip().upper()

    if not currency:
        raise ValueError("FINANCIAL_CURRENCY_REQUIRED")

    return currency


def _combine_source_refs(
    revenue_source_refs,
    spend_source_refs,
):
    revenue_refs = deepcopy(
        revenue_source_refs or []
    )

    spend_refs = deepcopy(
        spend_source_refs or []
    )

    return sorted(
        {
            str(ref).strip()
            for ref in revenue_refs + spend_refs
            if str(ref or "").strip()
        }
    )


def _result(
    *,
    kpi_id,
    value,
    availability,
    revenue,
    spend,
    currency,
    source_refs,
    calculation_type,
):
    return {
        "kpi_id": str(kpi_id),
        "value": value,
        "availability": availability,
        "revenue": revenue,
        "spend": spend,
        "currency": currency,
        "source_refs": source_refs,
        "calculation_type": calculation_type,
    }


def calculate_financial_kpi(
    *,
    kpi_id,
    revenue,
    spend,
    revenue_availability,
    spend_availability,
    revenue_source_refs,
    spend_source_refs,
    currency,
):
    normalized_kpi = str(
        kpi_id or ""
    ).strip().lower()

    if normalized_kpi not in SUPPORTED_FINANCIAL_KPIS:
        raise ValueError("FINANCIAL_KPI_NOT_SUPPORTED")

    revenue_state = _normalize_availability(
        revenue_availability
    )

    spend_state = _normalize_availability(
        spend_availability
    )

    normalized_currency = _normalize_currency(
        currency
    )

    source_refs = _combine_source_refs(
        revenue_source_refs,
        spend_source_refs,
    )

    calculation_type = (
        "ROAS"
        if normalized_kpi == "roas"
        else "MARKETING_ROI"
    )

    # ---------------------------------------------------------
    # Availability precedence
    # ---------------------------------------------------------

    if (
        revenue_state == "UNKNOWN"
        or spend_state == "UNKNOWN"
    ):
        return _result(
            kpi_id=normalized_kpi,
            value=None,
            availability="UNKNOWN",
            revenue=revenue,
            spend=spend,
            currency=normalized_currency,
            source_refs=source_refs,
            calculation_type=calculation_type,
        )

    if (
        revenue_state == "INSUFFICIENT_DATA"
        or spend_state == "INSUFFICIENT_DATA"
    ):
        return _result(
            kpi_id=normalized_kpi,
            value=None,
            availability="INSUFFICIENT_DATA",
            revenue=revenue,
            spend=spend,
            currency=normalized_currency,
            source_refs=source_refs,
            calculation_type=calculation_type,
        )

    if (
        revenue_state == "NOT_AVAILABLE"
        or spend_state == "NOT_AVAILABLE"
    ):
        return _result(
            kpi_id=normalized_kpi,
            value=None,
            availability="NOT_AVAILABLE",
            revenue=revenue,
            spend=spend,
            currency=normalized_currency,
            source_refs=source_refs,
            calculation_type=calculation_type,
        )

    # ---------------------------------------------------------
    # Missing values
    # ---------------------------------------------------------

    if revenue is None or spend is None:
        return _result(
            kpi_id=normalized_kpi,
            value=None,
            availability="UNKNOWN",
            revenue=revenue,
            spend=spend,
            currency=normalized_currency,
            source_refs=source_refs,
            calculation_type=calculation_type,
        )

    revenue_value = _normalize_number(revenue)
    spend_value = _normalize_number(spend)

    # ---------------------------------------------------------
    # Zero denominator
    # ---------------------------------------------------------

    if spend_value == 0:
        return _result(
            kpi_id=normalized_kpi,
            value=None,
            availability="NOT_AVAILABLE",
            revenue=revenue_value,
            spend=spend_value,
            currency=normalized_currency,
            source_refs=source_refs,
            calculation_type=calculation_type,
        )

    # ---------------------------------------------------------
    # Financial calculation
    # ---------------------------------------------------------

    if normalized_kpi == "roas":
        value = revenue_value / spend_value
    else:
        value = (
            revenue_value - spend_value
        ) / spend_value

    return _result(
        kpi_id=normalized_kpi,
        value=value,
        availability="AVAILABLE",
        revenue=revenue_value,
        spend=spend_value,
        currency=normalized_currency,
        source_refs=source_refs,
        calculation_type=calculation_type,
    )
