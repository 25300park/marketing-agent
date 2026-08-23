from copy import deepcopy
import math

from executive_kpi_financial import (
    FINANCIAL_VERSION,
    calculate_financial_kpi,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def expect_error(name, fn, code):
    try:
        fn()
    except ValueError as exc:
        ok(name, str(exc) == code)
        return
    raise AssertionError(name)


def base_kwargs():
    return {
        "revenue_availability": "AVAILABLE",
        "spend_availability": "AVAILABLE",
        "revenue_source_refs": ["7-1:revenue"],
        "spend_source_refs": ["7-8:spend"],
        "currency": "PHP",
    }


def main():
    ok(
        "EI_826_FINANCIAL_CONTRACT_PASS",
        FINANCIAL_VERSION == "EXECUTIVE_KPI_FINANCIAL/v1",
    )

    # ROAS
    result = calculate_financial_kpi(
        kpi_id="roas",
        revenue=500000,
        spend=100000,
        **base_kwargs(),
    )

    ok(
        "EI_826_ROAS_PASS",
        result["value"] == 5.0
        and result["availability"] == "AVAILABLE"
        and result["calculation_type"] == "ROAS",
    )

    # Marketing ROI
    result = calculate_financial_kpi(
        kpi_id="marketing_roi",
        revenue=500000,
        spend=100000,
        **base_kwargs(),
    )

    ok(
        "EI_826_MARKETING_ROI_PASS",
        result["value"] == 4.0
        and result["availability"] == "AVAILABLE"
        and result["calculation_type"] == "MARKETING_ROI",
    )

    # Zero revenue - ROAS
    result = calculate_financial_kpi(
        kpi_id="roas",
        revenue=0,
        spend=100,
        **base_kwargs(),
    )

    ok(
        "EI_826_ZERO_REVENUE_ROAS_PASS",
        result["value"] == 0.0
        and result["availability"] == "AVAILABLE",
    )

    # Zero revenue - ROI
    result = calculate_financial_kpi(
        kpi_id="marketing_roi",
        revenue=0,
        spend=100,
        **base_kwargs(),
    )

    ok(
        "EI_826_ZERO_REVENUE_ROI_PASS",
        result["value"] == -1.0
        and result["availability"] == "AVAILABLE",
    )

    # Zero spend
    result = calculate_financial_kpi(
        kpi_id="roas",
        revenue=100,
        spend=0,
        **base_kwargs(),
    )

    ok(
        "EI_826_ZERO_SPEND_NOT_AVAILABLE_PASS",
        result["value"] is None
        and result["availability"] == "NOT_AVAILABLE",
    )

    # None revenue
    result = calculate_financial_kpi(
        kpi_id="roas",
        revenue=None,
        spend=100,
        **base_kwargs(),
    )

    ok(
        "EI_826_NONE_REVENUE_UNKNOWN_PASS",
        result["value"] is None
        and result["availability"] == "UNKNOWN",
    )

    # None spend
    result = calculate_financial_kpi(
        kpi_id="roas",
        revenue=100,
        spend=None,
        **base_kwargs(),
    )

    ok(
        "EI_826_NONE_SPEND_UNKNOWN_PASS",
        result["value"] is None
        and result["availability"] == "UNKNOWN",
    )

    # UNKNOWN availability
    result = calculate_financial_kpi(
        kpi_id="roas",
        revenue=100,
        spend=20,
        revenue_availability="UNKNOWN",
        spend_availability="AVAILABLE",
        revenue_source_refs=["7-1:revenue"],
        spend_source_refs=["7-8:spend"],
        currency="PHP",
    )

    ok(
        "EI_826_UNKNOWN_AVAILABILITY_PASS",
        result["value"] is None
        and result["availability"] == "UNKNOWN",
    )

    # Insufficient data
    result = calculate_financial_kpi(
        kpi_id="roas",
        revenue=100,
        spend=20,
        revenue_availability="INSUFFICIENT_DATA",
        spend_availability="AVAILABLE",
        revenue_source_refs=["7-1:revenue"],
        spend_source_refs=["7-8:spend"],
        currency="PHP",
    )

    ok(
        "EI_826_INSUFFICIENT_DATA_PASS",
        result["value"] is None
        and result["availability"] == "INSUFFICIENT_DATA",
    )

    # Negative ROI result is valid
    result = calculate_financial_kpi(
        kpi_id="marketing_roi",
        revenue=50,
        spend=100,
        **base_kwargs(),
    )

    ok(
        "EI_826_NEGATIVE_ROI_RESULT_PASS",
        result["value"] == -0.5
        and result["availability"] == "AVAILABLE",
    )

    # Negative input rejected
    expect_error(
        "EI_826_NEGATIVE_INPUT_REJECTION_PASS",
        lambda: calculate_financial_kpi(
            kpi_id="roas",
            revenue=-1,
            spend=100,
            **base_kwargs(),
        ),
        "FINANCIAL_VALUE_INVALID",
    )

    # NaN rejected
    expect_error(
        "EI_826_NAN_REJECTION_PASS",
        lambda: calculate_financial_kpi(
            kpi_id="roas",
            revenue=math.nan,
            spend=100,
            **base_kwargs(),
        ),
        "FINANCIAL_VALUE_INVALID",
    )

    # Currency required
    expect_error(
        "EI_826_CURRENCY_REQUIRED_PASS",
        lambda: calculate_financial_kpi(
            kpi_id="roas",
            revenue=100,
            spend=20,
            revenue_availability="AVAILABLE",
            spend_availability="AVAILABLE",
            revenue_source_refs=["7-1:revenue"],
            spend_source_refs=["7-8:spend"],
            currency="",
        ),
        "FINANCIAL_CURRENCY_REQUIRED",
    )

    # Currency preserved
    result = calculate_financial_kpi(
        kpi_id="roas",
        revenue=100,
        spend=20,
        **base_kwargs(),
    )

    ok(
        "EI_826_CURRENCY_PRESERVED_PASS",
        result["currency"] == "PHP",
    )

    # No currency conversion
    result = calculate_financial_kpi(
        kpi_id="roas",
        revenue=100,
        spend=20,
        revenue_availability="AVAILABLE",
        spend_availability="AVAILABLE",
        revenue_source_refs=["7-1:revenue"],
        spend_source_refs=["7-8:spend"],
        currency="USD",
    )

    ok(
        "EI_826_NO_CURRENCY_CONVERSION_PASS",
        result["currency"] == "USD"
        and result["value"] == 5.0,
    )

    # Source refs
    result = calculate_financial_kpi(
        kpi_id="roas",
        revenue=100,
        spend=20,
        revenue_availability="AVAILABLE",
        spend_availability="AVAILABLE",
        revenue_source_refs=["7-1:revenue"],
        spend_source_refs=["7-8:spend"],
        currency="PHP",
    )

    ok(
        "EI_826_SOURCE_REFS_PASS",
        result["source_refs"] == [
            "7-1:revenue",
            "7-8:spend",
        ],
    )

    # Source ref deduplication
    result = calculate_financial_kpi(
        kpi_id="roas",
        revenue=100,
        spend=20,
        revenue_availability="AVAILABLE",
        spend_availability="AVAILABLE",
        revenue_source_refs=["same-source"],
        spend_source_refs=["same-source"],
        currency="PHP",
    )

    ok(
        "EI_826_SOURCE_REF_DEDUPLICATION_PASS",
        result["source_refs"] == ["same-source"],
    )

    # Determinism
    kwargs = {
        "kpi_id": "marketing_roi",
        "revenue": 500000,
        "spend": 100000,
        "revenue_availability": "AVAILABLE",
        "spend_availability": "AVAILABLE",
        "revenue_source_refs": ["7-1:revenue"],
        "spend_source_refs": ["7-8:spend"],
        "currency": "PHP",
    }

    first = calculate_financial_kpi(**kwargs)
    second = calculate_financial_kpi(**deepcopy(kwargs))

    ok(
        "EI_826_DETERMINISTIC_FINANCIAL_PASS",
        first == second,
    )

    # Input immutability
    immutable = deepcopy(kwargs)
    original = deepcopy(immutable)

    calculate_financial_kpi(**immutable)

    ok(
        "EI_826_INPUT_IMMUTABILITY_PASS",
        immutable == original,
    )

    # No efficiency KPI in Task 6
    import executive_kpi_financial as financial_module

    ok(
        "EI_826_NO_EFFICIENCY_KPI_PASS",
        not hasattr(financial_module, "calculate_cpl")
        and not hasattr(financial_module, "calculate_cpql")
        and not hasattr(financial_module, "calculate_cpa"),
    )

    forbidden = (
        "write_phase7",
        "update_phase7",
        "save_phase7",
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
    )

    ok(
        "EI_826_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(financial_module, name)
            for name in forbidden
        ),
    )

    print("EI_826_FINANCIAL_GATE_PASS = True")


if __name__ == "__main__":
    main()
