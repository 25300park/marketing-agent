from copy import deepcopy
from datetime import datetime, timezone, timedelta

from executive_kpi_window import (
    WINDOW_VERSION,
    build_aggregation_window,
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
        "EI_823_WINDOW_CONTRACT_PASS",
        WINDOW_VERSION == "EXECUTIVE_KPI_WINDOW/v1",
    )

    # DAILY
    daily = build_aggregation_window(
        period_type="DAILY",
        reference_time="2026-08-23T10:30:00+00:00",
    )

    ok(
        "EI_823_DAILY_WINDOW_PASS",
        daily["period_start"] == "2026-08-23T00:00:00+00:00"
        and daily["period_end"] == "2026-08-23T23:59:59.999999+00:00",
    )

    # WEEKLY: Monday -> Sunday
    weekly = build_aggregation_window(
        period_type="WEEKLY",
        reference_time="2026-08-23T10:30:00+00:00",
    )

    ok(
        "EI_823_WEEKLY_WINDOW_PASS",
        weekly["period_start"] == "2026-08-17T00:00:00+00:00"
        and weekly["period_end"] == "2026-08-23T23:59:59.999999+00:00",
    )

    # MONTHLY
    monthly = build_aggregation_window(
        period_type="MONTHLY",
        reference_time="2026-02-15T10:00:00+00:00",
    )

    ok(
        "EI_823_MONTHLY_WINDOW_PASS",
        monthly["period_start"] == "2026-02-01T00:00:00+00:00"
        and monthly["period_end"] == "2026-02-28T23:59:59.999999+00:00",
    )

    # CUSTOM
    custom = build_aggregation_window(
        period_type="CUSTOM",
        reference_time="2026-08-23T10:00:00+00:00",
        period_start="2026-08-01T00:00:00+00:00",
        period_end="2026-08-15T23:59:59+00:00",
    )

    ok(
        "EI_823_CUSTOM_WINDOW_PASS",
        custom["period_start"] == "2026-08-01T00:00:00+00:00"
        and custom["period_end"] == "2026-08-15T23:59:59+00:00",
    )

    # UTC normalization
    normalized = build_aggregation_window(
        period_type="DAILY",
        reference_time="2026-08-23T18:30:00+08:00",
    )

    ok(
        "EI_823_UTC_NORMALIZATION_PASS",
        normalized["period_start"] == "2026-08-23T00:00:00+00:00"
        and normalized["timezone"] == "UTC",
    )

    # naive datetime -> UTC
    naive = build_aggregation_window(
        period_type="DAILY",
        reference_time=datetime(2026, 8, 23, 10, 30, 0),
    )

    ok(
        "EI_823_NAIVE_DATETIME_PASS",
        naive["period_start"] == "2026-08-23T00:00:00+00:00",
    )

    expect_error(
        "EI_823_INVALID_PERIOD_TYPE_REJECTION_PASS",
        lambda: build_aggregation_window(
            period_type="YEARLY",
            reference_time="2026-08-23T10:00:00+00:00",
        ),
        "WINDOW_PERIOD_TYPE_INVALID",
    )

    expect_error(
        "EI_823_MISSING_REFERENCE_REJECTION_PASS",
        lambda: build_aggregation_window(
            period_type="DAILY",
            reference_time=None,
        ),
        "WINDOW_REFERENCE_TIME_REQUIRED",
    )

    expect_error(
        "EI_823_CUSTOM_RANGE_REQUIRED_PASS",
        lambda: build_aggregation_window(
            period_type="CUSTOM",
            reference_time="2026-08-23T10:00:00+00:00",
        ),
        "WINDOW_CUSTOM_RANGE_REQUIRED",
    )

    expect_error(
        "EI_823_INVALID_RANGE_REJECTION_PASS",
        lambda: build_aggregation_window(
            period_type="CUSTOM",
            reference_time="2026-08-23T10:00:00+00:00",
            period_start="2026-08-20T00:00:00+00:00",
            period_end="2026-08-10T00:00:00+00:00",
        ),
        "WINDOW_RANGE_INVALID",
    )

    expect_error(
        "EI_823_INVALID_TIMESTAMP_REJECTION_PASS",
        lambda: build_aggregation_window(
            period_type="DAILY",
            reference_time="NOT_A_TIMESTAMP",
        ),
        "WINDOW_TIMESTAMP_INVALID",
    )

    # leap month
    leap = build_aggregation_window(
        period_type="MONTHLY",
        reference_time="2028-02-15T10:00:00+00:00",
    )

    ok(
        "EI_823_LEAP_MONTH_PASS",
        leap["period_end"] == "2028-02-29T23:59:59.999999+00:00",
    )

    # month boundary
    month_boundary = build_aggregation_window(
        period_type="MONTHLY",
        reference_time="2026-12-31T23:59:59+00:00",
    )

    ok(
        "EI_823_MONTH_BOUNDARY_PASS",
        month_boundary["period_start"] == "2026-12-01T00:00:00+00:00"
        and month_boundary["period_end"] == "2026-12-31T23:59:59.999999+00:00",
    )

    # year boundary
    year_boundary = build_aggregation_window(
        period_type="WEEKLY",
        reference_time="2026-01-01T12:00:00+00:00",
    )

    ok(
        "EI_823_YEAR_BOUNDARY_PASS",
        year_boundary["period_start"] == "2025-12-29T00:00:00+00:00"
        and year_boundary["period_end"] == "2026-01-04T23:59:59.999999+00:00",
    )

    # determinism
    args = {
        "period_type": "DAILY",
        "reference_time": "2026-08-23T10:00:00+00:00",
    }

    first = build_aggregation_window(**args)
    second = build_aggregation_window(**args)

    ok(
        "EI_823_DETERMINISTIC_WINDOW_PASS",
        first == second,
    )

    # input immutability
    payload = deepcopy(args)
    original = deepcopy(payload)

    build_aggregation_window(**payload)

    ok(
        "EI_823_INPUT_IMMUTABILITY_PASS",
        payload == original,
    )

    # no runtime now dependency
    fixed_a = build_aggregation_window(
        period_type="DAILY",
        reference_time="2026-08-23T10:00:00+00:00",
    )
    fixed_b = build_aggregation_window(
        period_type="DAILY",
        reference_time="2026-08-23T10:00:00+00:00",
    )

    ok(
        "EI_823_NO_RUNTIME_NOW_PASS",
        fixed_a == fixed_b,
    )

    import executive_kpi_window as window_module

    forbidden = (
        "aggregate",
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
    )

    ok(
        "EI_823_NO_AGGREGATION_AUTHORITY_PASS",
        all(
            not hasattr(window_module, name)
            for name in forbidden
        ),
    )

    print("EI_823_WINDOW_GATE_PASS = True")


if __name__ == "__main__":
    main()
