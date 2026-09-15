from copy import deepcopy
import math

from executive_kpi_efficiency import (
    EFFICIENCY_VERSION,
    calculate_efficiency_kpi,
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
        "spend_availability": "AVAILABLE",
        "outcome_availability": "AVAILABLE",
        "spend_source_refs": ["7-8:spend"],
        "outcome_source_refs": ["7-7:outcome"],
        "currency": "PHP",
    }


def main():
    ok(
        "EI_827_EFFICIENCY_CONTRACT_PASS",
        EFFICIENCY_VERSION == "EXECUTIVE_KPI_EFFICIENCY/v1",
    )

    # CPL
    result = calculate_efficiency_kpi(
        kpi_id="cpl",
        spend=1000,
        outcome_count=20,
        **base_kwargs(),
    )

    ok(
        "EI_827_CPL_PASS",
        result["value"] == 50.0
        and result["availability"] == "AVAILABLE"
        and result["calculation_type"] == "CPL",
    )

    # CPQL
    result = calculate_efficiency_kpi(
        kpi_id="cpql",
        spend=1200,
        outcome_count=12,
        **base_kwargs(),
    )

    ok(
        "EI_827_CPQL_PASS",
        result["value"] == 100.0
        and result["calculation_type"] == "CPQL",
    )

    # CPA
    result = calculate_efficiency_kpi(
        kpi_id="cpa",
        spend=1500,
        outcome_count=5,
        **base_kwargs(),
    )

    ok(
        "EI_827_CPA_PASS",
        result["value"] == 300.0
        and result["calculation_type"] == "CPA",
    )

    # Zero spend is valid
    result = calculate_efficiency_kpi(
        kpi_id="cpl",
        spend=0,
        outcome_count=10,
        **base_kwargs(),
    )

    ok(
        "EI_827_ZERO_SPEND_PASS",
        result["value"] == 0.0
        and result["availability"] == "AVAILABLE",
    )

    # Zero outcome
    result = calculate_efficiency_kpi(
        kpi_id="cpl",
        spend=1000,
        outcome_count=0,
        **base_kwargs(),
    )

    ok(
        "EI_827_ZERO_OUTCOME_NOT_AVAILABLE_PASS",
        result["value"] is None
        and result["availability"] == "NOT_AVAILABLE",
    )

    # None spend
    result = calculate_efficiency_kpi(
        kpi_id="cpl",
        spend=None,
        outcome_count=10,
        **base_kwargs(),
    )

    ok(
        "EI_827_NONE_SPEND_UNKNOWN_PASS",
        result["value"] is None
        and result["availability"] == "UNKNOWN",
    )

    # None outcome
    result = calculate_efficiency_kpi(
        kpi_id="cpl",
        spend=1000,
        outcome_count=None,
        **base_kwargs(),
    )

    ok(
        "EI_827_NONE_OUTCOME_UNKNOWN_PASS",
        result["value"] is None
        and result["availability"] == "UNKNOWN",
    )

    # UNKNOWN availability
    result = calculate_efficiency_kpi(
        kpi_id="cpl",
        spend=1000,
        outcome_count=10,
        spend_availability="UNKNOWN",
        outcome_availability="AVAILABLE",
        spend_source_refs=["7-8:spend"],
        outcome_source_refs=["7-1:leads"],
        currency="PHP",
    )

    ok(
        "EI_827_UNKNOWN_AVAILABILITY_PASS",
        result["value"] is None
        and result["availability"] == "UNKNOWN",
    )

    # Insufficient data
    result = calculate_efficiency_kpi(
        kpi_id="cpl",
        spend=1000,
        outcome_count=10,
        spend_availability="INSUFFICIENT_DATA",
        outcome_availability="AVAILABLE",
        spend_source_refs=["7-8:spend"],
        outcome_source_refs=["7-1:leads"],
        currency="PHP",
    )

    ok(
        "EI_827_INSUFFICIENT_DATA_PASS",
        result["value"] is None
        and result["availability"] == "INSUFFICIENT_DATA",
    )

    # Negative input rejected
    expect_error(
        "EI_827_NEGATIVE_INPUT_REJECTION_PASS",
        lambda: calculate_efficiency_kpi(
            kpi_id="cpl",
            spend=-1,
            outcome_count=10,
            **base_kwargs(),
        ),
        "EFFICIENCY_VALUE_INVALID",
    )

    # NaN rejected
    expect_error(
        "EI_827_NAN_REJECTION_PASS",
        lambda: calculate_efficiency_kpi(
            kpi_id="cpl",
            spend=math.nan,
            outcome_count=10,
            **base_kwargs(),
        ),
        "EFFICIENCY_VALUE_INVALID",
    )

    # Currency required
    expect_error(
        "EI_827_CURRENCY_REQUIRED_PASS",
        lambda: calculate_efficiency_kpi(
            kpi_id="cpl",
            spend=1000,
            outcome_count=10,
            spend_availability="AVAILABLE",
            outcome_availability="AVAILABLE",
            spend_source_refs=["7-8:spend"],
            outcome_source_refs=["7-1:leads"],
            currency="",
        ),
        "EFFICIENCY_CURRENCY_REQUIRED",
    )

    # Currency preserved
    result = calculate_efficiency_kpi(
        kpi_id="cpl",
        spend=1000,
        outcome_count=10,
        **base_kwargs(),
    )

    ok(
        "EI_827_CURRENCY_PRESERVED_PASS",
        result["currency"] == "PHP",
    )

    # No currency conversion
    result = calculate_efficiency_kpi(
        kpi_id="cpl",
        spend=1000,
        outcome_count=10,
        spend_availability="AVAILABLE",
        outcome_availability="AVAILABLE",
        spend_source_refs=["7-8:spend"],
        outcome_source_refs=["7-1:leads"],
        currency="USD",
    )

    ok(
        "EI_827_NO_CURRENCY_CONVERSION_PASS",
        result["currency"] == "USD"
        and result["value"] == 100.0,
    )

    # Source refs
    result = calculate_efficiency_kpi(
        kpi_id="cpl",
        spend=1000,
        outcome_count=10,
        spend_availability="AVAILABLE",
        outcome_availability="AVAILABLE",
        spend_source_refs=["7-8:spend"],
        outcome_source_refs=["7-1:leads"],
        currency="PHP",
    )

    ok(
        "EI_827_SOURCE_REFS_PASS",
        result["source_refs"] == [
            "7-1:leads",
            "7-8:spend",
        ],
    )

    # Source ref deduplication
    result = calculate_efficiency_kpi(
        kpi_id="cpl",
        spend=1000,
        outcome_count=10,
        spend_availability="AVAILABLE",
        outcome_availability="AVAILABLE",
        spend_source_refs=["same-source"],
        outcome_source_refs=["same-source"],
        currency="PHP",
    )

    ok(
        "EI_827_SOURCE_REF_DEDUPLICATION_PASS",
        result["source_refs"] == ["same-source"],
    )

    # Determinism
    kwargs = {
        "kpi_id": "cpql",
        "spend": 1200,
        "outcome_count": 12,
        "spend_availability": "AVAILABLE",
        "outcome_availability": "AVAILABLE",
        "spend_source_refs": ["7-8:spend"],
        "outcome_source_refs": ["7-7:qualified_leads"],
        "currency": "PHP",
    }

    first = calculate_efficiency_kpi(**kwargs)
    second = calculate_efficiency_kpi(**deepcopy(kwargs))

    ok(
        "EI_827_DETERMINISTIC_EFFICIENCY_PASS",
        first == second,
    )

    # Input immutability
    immutable = deepcopy(kwargs)
    original = deepcopy(immutable)

    calculate_efficiency_kpi(**immutable)

    ok(
        "EI_827_INPUT_IMMUTABILITY_PASS",
        immutable == original,
    )

    # No financial KPI helper here
    import executive_kpi_efficiency as efficiency_module

    ok(
        "EI_827_NO_FINANCIAL_KPI_PASS",
        not hasattr(efficiency_module, "calculate_roas")
        and not hasattr(efficiency_module, "calculate_roi")
        and not hasattr(efficiency_module, "calculate_marketing_roi"),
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
        "EI_827_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(efficiency_module, name)
            for name in forbidden
        ),
    )

    print("EI_827_EFFICIENCY_GATE_PASS = True")


if __name__ == "__main__":
    main()
