from copy import deepcopy

from executive_kpi_aggregator import (
    AGGREGATOR_VERSION,
    aggregate_metric,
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


def base_window():
    return {
        "period_start": "2026-08-01T00:00:00+00:00",
        "period_end": "2026-08-31T23:59:59.999999+00:00",
    }


def obs(value, observed_at, source_ref):
    return {
        "metric_value": value,
        "observed_at": observed_at,
        "source_ref": source_ref,
        "quality": "VALID",
    }


def main():
    ok(
        "EI_824_AGGREGATOR_CONTRACT_PASS",
        AGGREGATOR_VERSION == "EXECUTIVE_KPI_BASIC_AGGREGATOR/v1",
    )

    observations = [
        obs(10, "2026-08-10T10:00:00+00:00", "source-1"),
        obs(20, "2026-08-11T10:00:00+00:00", "source-2"),
        obs(0, "2026-08-12T10:00:00+00:00", "source-3"),
    ]

    # SUM
    result = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="SUM",
        observations=observations,
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_SUM_PASS",
        result["value"] == 30
        and result["availability"] == "AVAILABLE"
        and result["included_count"] == 3,
    )

    # COUNT
    result = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="COUNT",
        observations=observations,
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_COUNT_PASS",
        result["value"] == 3
        and result["availability"] == "AVAILABLE",
    )

    # AVERAGE
    result = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="AVERAGE",
        observations=observations,
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_AVERAGE_PASS",
        result["value"] == 10.0
        and result["availability"] == "AVAILABLE",
    )

    # LATEST
    result = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="LATEST",
        observations=observations,
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_LATEST_PASS",
        result["value"] == 0
        and result["included_count"] == 3,
    )

    # Window filter
    with_outside = observations + [
        obs(
            999,
            "2026-09-01T00:00:00+00:00",
            "outside-source",
        )
    ]

    result = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="SUM",
        observations=with_outside,
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_WINDOW_FILTER_PASS",
        result["value"] == 30
        and result["observation_count"] == 4
        and result["included_count"] == 3
        and result["excluded_count"] == 1,
    )

    # Zero preserved
    zero_result = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="SUM",
        observations=[
            obs(
                0,
                "2026-08-10T10:00:00+00:00",
                "zero-source",
            )
        ],
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_ZERO_VALUE_PRESERVED_PASS",
        zero_result["value"] == 0
        and zero_result["availability"] == "AVAILABLE",
    )

    # None != zero
    none_result = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="SUM",
        observations=[
            obs(
                None,
                "2026-08-10T10:00:00+00:00",
                "none-source",
            ),
            obs(
                10,
                "2026-08-11T10:00:00+00:00",
                "valid-source",
            ),
        ],
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_NONE_NOT_ZERO_PASS",
        none_result["value"] == 10
        and none_result["included_count"] == 1,
    )

    # UNKNOWN != zero
    unknown_result = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="SUM",
        observations=[
            obs(
                "UNKNOWN",
                "2026-08-10T10:00:00+00:00",
                "unknown-source",
            ),
            obs(
                10,
                "2026-08-11T10:00:00+00:00",
                "valid-source",
            ),
        ],
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_UNKNOWN_NOT_ZERO_PASS",
        unknown_result["value"] == 10
        and unknown_result["included_count"] == 1,
    )

    # Empty input
    empty_result = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="SUM",
        observations=[],
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_EMPTY_INPUT_INSUFFICIENT_PASS",
        empty_result["value"] is None
        and empty_result["availability"] == "INSUFFICIENT_DATA",
    )

    # All unknown
    all_unknown = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="SUM",
        observations=[
            obs(
                None,
                "2026-08-10T10:00:00+00:00",
                "none-source",
            ),
            obs(
                "UNKNOWN",
                "2026-08-11T10:00:00+00:00",
                "unknown-source",
            ),
        ],
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_ALL_UNKNOWN_PASS",
        all_unknown["value"] is None
        and all_unknown["availability"] == "UNKNOWN",
    )

    # Partial valid values
    partial = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="AVERAGE",
        observations=[
            obs(
                10,
                "2026-08-10T10:00:00+00:00",
                "source-1",
            ),
            obs(
                None,
                "2026-08-11T10:00:00+00:00",
                "source-2",
            ),
            obs(
                30,
                "2026-08-12T10:00:00+00:00",
                "source-3",
            ),
        ],
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_PARTIAL_VALID_VALUES_PASS",
        partial["value"] == 20.0
        and partial["included_count"] == 2,
    )

    # Invalid numeric value
    expect_error(
        "EI_824_INVALID_VALUE_REJECTION_PASS",
        lambda: aggregate_metric(
            kpi_id="revenue",
            aggregation_type="SUM",
            observations=[
                obs(
                    "INVALID_NUMBER",
                    "2026-08-10T10:00:00+00:00",
                    "bad-source",
                )
            ],
            window=base_window(),
            dimension="GLOBAL",
        ),
        "AGGREGATION_VALUE_INVALID",
    )

    # Latest order independence
    unordered = [
        obs(
            30,
            "2026-08-12T10:00:00+00:00",
            "source-3",
        ),
        obs(
            10,
            "2026-08-10T10:00:00+00:00",
            "source-1",
        ),
        obs(
            20,
            "2026-08-11T10:00:00+00:00",
            "source-2",
        ),
    ]

    latest_unordered = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="LATEST",
        observations=unordered,
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_LATEST_ORDER_INDEPENDENCE_PASS",
        latest_unordered["value"] == 30,
    )

    # Latest conflict
    expect_error(
        "EI_824_LATEST_CONFLICT_REJECTION_PASS",
        lambda: aggregate_metric(
            kpi_id="revenue",
            aggregation_type="LATEST",
            observations=[
                obs(
                    10,
                    "2026-08-12T10:00:00+00:00",
                    "source-a",
                ),
                obs(
                    20,
                    "2026-08-12T10:00:00+00:00",
                    "source-b",
                ),
            ],
            window=base_window(),
            dimension="GLOBAL",
        ),
        "AGGREGATION_LATEST_CONFLICT",
    )

    # Source refs
    result = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="SUM",
        observations=observations,
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_SOURCE_REFS_PASS",
        result["source_refs"] == [
            "source-1",
            "source-2",
            "source-3",
        ],
    )

    # Source ref deduplication
    duplicated_sources = [
        obs(
            10,
            "2026-08-10T10:00:00+00:00",
            "same-source",
        ),
        obs(
            20,
            "2026-08-11T10:00:00+00:00",
            "same-source",
        ),
    ]

    result = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="SUM",
        observations=duplicated_sources,
        window=base_window(),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_SOURCE_REF_DEDUPLICATION_PASS",
        result["source_refs"] == ["same-source"],
    )

    # Determinism
    first = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="SUM",
        observations=observations,
        window=base_window(),
        dimension="GLOBAL",
    )

    second = aggregate_metric(
        kpi_id="revenue",
        aggregation_type="SUM",
        observations=deepcopy(observations),
        window=deepcopy(base_window()),
        dimension="GLOBAL",
    )

    ok(
        "EI_824_DETERMINISTIC_AGGREGATION_PASS",
        first == second,
    )

    # Input immutability
    immutable_obs = deepcopy(observations)
    immutable_window = deepcopy(base_window())
    original_obs = deepcopy(immutable_obs)
    original_window = deepcopy(immutable_window)

    aggregate_metric(
        kpi_id="revenue",
        aggregation_type="SUM",
        observations=immutable_obs,
        window=immutable_window,
        dimension="GLOBAL",
    )

    ok(
        "EI_824_INPUT_IMMUTABILITY_PASS",
        immutable_obs == original_obs
        and immutable_window == original_window,
    )

    # Ratio / derived not implemented yet
    expect_error(
        "EI_824_NO_RATIO_PASS",
        lambda: aggregate_metric(
            kpi_id="conversion_rate",
            aggregation_type="RATIO",
            observations=observations,
            window=base_window(),
            dimension="GLOBAL",
        ),
        "AGGREGATION_TYPE_NOT_SUPPORTED",
    )

    expect_error(
        "EI_824_NO_DERIVED_PASS",
        lambda: aggregate_metric(
            kpi_id="roi",
            aggregation_type="DERIVED",
            observations=observations,
            window=base_window(),
            dimension="GLOBAL",
        ),
        "AGGREGATION_TYPE_NOT_SUPPORTED",
    )

    import executive_kpi_aggregator as aggregator_module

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
        "EI_824_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(aggregator_module, name)
            for name in forbidden
        ),
    )

    print("EI_824_AGGREGATOR_GATE_PASS = True")


if __name__ == "__main__":
    main()
