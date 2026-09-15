from copy import deepcopy
import math

from executive_kpi_semantics import (
    SEMANTICS_VERSION,
    AVAILABILITY_STATES,
    VALUE_CLASSES,
    normalize_availability,
    resolve_availability,
    classify_metric_value,
    preserve_missing_semantics,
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


def main():
    ok(
        "EI_829_SEMANTICS_CONTRACT_PASS",
        SEMANTICS_VERSION == "EXECUTIVE_KPI_SEMANTICS/v1"
        and AVAILABILITY_STATES == (
            "AVAILABLE",
            "NOT_AVAILABLE",
            "UNKNOWN",
            "INSUFFICIENT_DATA",
        )
        and VALUE_CLASSES == (
            "VALID_ZERO",
            "VALID_VALUE",
            "MISSING",
            "UNKNOWN",
        ),
    )

    # Zero is valid
    ok(
        "EI_829_ZERO_IS_VALID_PASS",
        classify_metric_value(0) == "VALID_ZERO"
        and preserve_missing_semantics(0) == 0,
    )

    # None is missing
    ok(
        "EI_829_NONE_IS_MISSING_PASS",
        classify_metric_value(None) == "MISSING"
        and preserve_missing_semantics(None) is None,
    )

    # UNKNOWN distinct
    ok(
        "EI_829_UNKNOWN_DISTINCT_PASS",
        classify_metric_value("UNKNOWN") == "UNKNOWN"
        and preserve_missing_semantics("UNKNOWN") == "UNKNOWN",
    )

    # NOT_AVAILABLE distinct
    ok(
        "EI_829_NOT_AVAILABLE_DISTINCT_PASS",
        normalize_availability("not_available") == "NOT_AVAILABLE",
    )

    # INSUFFICIENT_DATA distinct
    ok(
        "EI_829_INSUFFICIENT_DISTINCT_PASS",
        normalize_availability("insufficient_data")
        == "INSUFFICIENT_DATA",
    )

    # Missing != Zero
    ok(
        "EI_829_NONE_NOT_ZERO_PASS",
        preserve_missing_semantics(None) != 0,
    )

    ok(
        "EI_829_UNKNOWN_NOT_ZERO_PASS",
        preserve_missing_semantics("UNKNOWN") != 0,
    )

    ok(
        "EI_829_NOT_AVAILABLE_NOT_ZERO_PASS",
        normalize_availability("NOT_AVAILABLE") != 0,
    )

    ok(
        "EI_829_INSUFFICIENT_NOT_ZERO_PASS",
        normalize_availability("INSUFFICIENT_DATA") != 0,
    )

    # Availability precedence
    ok(
        "EI_829_UNKNOWN_PRECEDENCE_PASS",
        resolve_availability(
            ["AVAILABLE", "UNKNOWN", "NOT_AVAILABLE"]
        )
        == "UNKNOWN",
    )

    ok(
        "EI_829_INSUFFICIENT_PRECEDENCE_PASS",
        resolve_availability(
            ["AVAILABLE", "NOT_AVAILABLE", "INSUFFICIENT_DATA"]
        )
        == "INSUFFICIENT_DATA",
    )

    ok(
        "EI_829_NOT_AVAILABLE_PRECEDENCE_PASS",
        resolve_availability(
            ["AVAILABLE", "NOT_AVAILABLE"]
        )
        == "NOT_AVAILABLE",
    )

    ok(
        "EI_829_AVAILABLE_PASS",
        resolve_availability(
            ["AVAILABLE", "AVAILABLE"]
        )
        == "AVAILABLE",
    )

    # Invalid values
    expect_error(
        "EI_829_INVALID_NAN_REJECTION_PASS",
        lambda: classify_metric_value(math.nan),
        "SEMANTIC_VALUE_INVALID",
    )

    expect_error(
        "EI_829_INVALID_INFINITY_REJECTION_PASS",
        lambda: classify_metric_value(math.inf),
        "SEMANTIC_VALUE_INVALID",
    )

    expect_error(
        "EI_829_INVALID_TEXT_REJECTION_PASS",
        lambda: classify_metric_value("INVALID_TEXT"),
        "SEMANTIC_VALUE_INVALID",
    )

    # Determinism
    values = [
        "AVAILABLE",
        "NOT_AVAILABLE",
        "INSUFFICIENT_DATA",
    ]

    first = resolve_availability(values)
    second = resolve_availability(deepcopy(values))

    ok(
        "EI_829_DETERMINISTIC_SEMANTICS_PASS",
        first == second,
    )

    # Input immutability
    immutable = [
        "AVAILABLE",
        "NOT_AVAILABLE",
    ]
    original = deepcopy(immutable)

    resolve_availability(immutable)

    ok(
        "EI_829_INPUT_IMMUTABILITY_PASS",
        immutable == original,
    )

    # No synthetic zero
    ok(
        "EI_829_NO_SYNTHETIC_ZERO_PASS",
        preserve_missing_semantics(None) is None
        and preserve_missing_semantics("UNKNOWN") == "UNKNOWN",
    )

    import executive_kpi_semantics as semantics_module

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
        "EI_829_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(semantics_module, name)
            for name in forbidden
        ),
    )

    print("EI_829_SEMANTICS_GATE_PASS = True")


if __name__ == "__main__":
    main()
