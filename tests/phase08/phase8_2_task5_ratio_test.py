from copy import deepcopy
import math

from executive_kpi_ratio import (
    RATIO_VERSION,
    calculate_ratio_kpi,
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
        "numerator_availability": "AVAILABLE",
        "denominator_availability": "AVAILABLE",
        "numerator_source_refs": ["7-1:a"],
        "denominator_source_refs": ["7-1:b"],
    }


def main():
    ok(
        "EI_825_RATIO_CONTRACT_PASS",
        RATIO_VERSION == "EXECUTIVE_KPI_RATIO/v1",
    )

    # conversion rate
    result = calculate_ratio_kpi(
        kpi_id="conversion_rate",
        numerator=8,
        denominator=100,
        **base_kwargs(),
    )

    ok(
        "EI_825_CONVERSION_RATE_PASS",
        result["value"] == 0.08
        and result["availability"] == "AVAILABLE"
        and result["calculation_type"] == "RATIO",
    )

    # qualified lead rate
    result = calculate_ratio_kpi(
        kpi_id="qualified_lead_rate",
        numerator=25,
        denominator=100,
        **base_kwargs(),
    )

    ok(
        "EI_825_QUALIFIED_LEAD_RATE_PASS",
        result["value"] == 0.25,
    )

    # appointment rate
    result = calculate_ratio_kpi(
        kpi_id="appointment_rate",
        numerator=12,
        denominator=80,
        **base_kwargs(),
    )

    ok(
        "EI_825_APPOINTMENT_RATE_PASS",
        result["value"] == 0.15,
    )

    # CTR
    result = calculate_ratio_kpi(
        kpi_id="click_through_rate",
        numerator=50,
        denominator=1000,
        **base_kwargs(),
    )

    ok(
        "EI_825_CTR_PASS",
        result["value"] == 0.05,
    )

    # engagement rate
    result = calculate_ratio_kpi(
        kpi_id="engagement_rate",
        numerator=90,
        denominator=300,
        **base_kwargs(),
    )

    ok(
        "EI_825_ENGAGEMENT_RATE_PASS",
        result["value"] == 0.3,
    )

    # zero numerator is valid
    result = calculate_ratio_kpi(
        kpi_id="conversion_rate",
        numerator=0,
        denominator=100,
        **base_kwargs(),
    )

    ok(
        "EI_825_ZERO_NUMERATOR_PASS",
        result["value"] == 0.0
        and result["availability"] == "AVAILABLE",
    )

    # zero denominator
    result = calculate_ratio_kpi(
        kpi_id="conversion_rate",
        numerator=10,
        denominator=0,
        **base_kwargs(),
    )

    ok(
        "EI_825_ZERO_DENOMINATOR_NOT_AVAILABLE_PASS",
        result["value"] is None
        and result["availability"] == "NOT_AVAILABLE",
    )

    # None numerator
    result = calculate_ratio_kpi(
        kpi_id="conversion_rate",
        numerator=None,
        denominator=100,
        **base_kwargs(),
    )

    ok(
        "EI_825_NONE_NUMERATOR_UNKNOWN_PASS",
        result["value"] is None
        and result["availability"] == "UNKNOWN",
    )

    # None denominator
    result = calculate_ratio_kpi(
        kpi_id="conversion_rate",
        numerator=10,
        denominator=None,
        **base_kwargs(),
    )

    ok(
        "EI_825_NONE_DENOMINATOR_UNKNOWN_PASS",
        result["value"] is None
        and result["availability"] == "UNKNOWN",
    )

    # UNKNOWN availability precedence
    result = calculate_ratio_kpi(
        kpi_id="conversion_rate",
        numerator=10,
        denominator=100,
        numerator_availability="UNKNOWN",
        denominator_availability="AVAILABLE",
        numerator_source_refs=["7-1:a"],
        denominator_source_refs=["7-1:b"],
    )

    ok(
        "EI_825_UNKNOWN_AVAILABILITY_PASS",
        result["value"] is None
        and result["availability"] == "UNKNOWN",
    )

    # insufficient data
    result = calculate_ratio_kpi(
        kpi_id="conversion_rate",
        numerator=10,
        denominator=100,
        numerator_availability="INSUFFICIENT_DATA",
        denominator_availability="AVAILABLE",
        numerator_source_refs=["7-1:a"],
        denominator_source_refs=["7-1:b"],
    )

    ok(
        "EI_825_INSUFFICIENT_DATA_PASS",
        result["value"] is None
        and result["availability"] == "INSUFFICIENT_DATA",
    )

    # negative values rejected
    expect_error(
        "EI_825_INVALID_NEGATIVE_REJECTION_PASS",
        lambda: calculate_ratio_kpi(
            kpi_id="conversion_rate",
            numerator=-1,
            denominator=100,
            **base_kwargs(),
        ),
        "RATIO_VALUE_INVALID",
    )

    # NaN rejected
    expect_error(
        "EI_825_INVALID_NAN_REJECTION_PASS",
        lambda: calculate_ratio_kpi(
            kpi_id="conversion_rate",
            numerator=math.nan,
            denominator=100,
            **base_kwargs(),
        ),
        "RATIO_VALUE_INVALID",
    )

    # source refs
    result = calculate_ratio_kpi(
        kpi_id="conversion_rate",
        numerator=10,
        denominator=100,
        numerator_availability="AVAILABLE",
        denominator_availability="AVAILABLE",
        numerator_source_refs=["7-1:a"],
        denominator_source_refs=["7-2:b"],
    )

    ok(
        "EI_825_SOURCE_REFS_PASS",
        result["source_refs"] == [
            "7-1:a",
            "7-2:b",
        ],
    )

    # source ref dedup
    result = calculate_ratio_kpi(
        kpi_id="conversion_rate",
        numerator=10,
        denominator=100,
        numerator_availability="AVAILABLE",
        denominator_availability="AVAILABLE",
        numerator_source_refs=["same-source"],
        denominator_source_refs=["same-source"],
    )

    ok(
        "EI_825_SOURCE_REF_DEDUPLICATION_PASS",
        result["source_refs"] == ["same-source"],
    )

    # determinism
    kwargs = {
        "kpi_id": "conversion_rate",
        "numerator": 10,
        "denominator": 100,
        "numerator_availability": "AVAILABLE",
        "denominator_availability": "AVAILABLE",
        "numerator_source_refs": ["7-1:a"],
        "denominator_source_refs": ["7-1:b"],
    }

    first = calculate_ratio_kpi(**kwargs)
    second = calculate_ratio_kpi(**deepcopy(kwargs))

    ok(
        "EI_825_DETERMINISTIC_RATIO_PASS",
        first == second,
    )

    # input immutability
    immutable = deepcopy(kwargs)
    original = deepcopy(immutable)

    calculate_ratio_kpi(**immutable)

    ok(
        "EI_825_INPUT_IMMUTABILITY_PASS",
        immutable == original,
    )

    # ratio remains unit fraction, no percent conversion
    result = calculate_ratio_kpi(**kwargs)

    ok(
        "EI_825_NO_PERCENT_CONVERSION_PASS",
        result["value"] == 0.1
        and result["value"] != 10,
    )

    # no financial KPI helper in this task
    import executive_kpi_ratio as ratio_module

    ok(
        "EI_825_NO_FINANCIAL_KPI_PASS",
        not hasattr(ratio_module, "calculate_roi")
        and not hasattr(ratio_module, "calculate_roas")
        and not hasattr(ratio_module, "calculate_cpl")
        and not hasattr(ratio_module, "calculate_cpa"),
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
        "EI_825_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(ratio_module, name)
            for name in forbidden
        ),
    )

    print("EI_825_RATIO_GATE_PASS = True")


if __name__ == "__main__":
    main()
