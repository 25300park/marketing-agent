from copy import deepcopy

from executive_kpi_dimensions import (
    DIMENSION_VERSION,
    KPI_DIMENSIONS,
    aggregate_dimension_kpi,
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


def member(
    value,
    availability,
    dimension,
    dimension_key,
    observed_at,
    source_refs,
):
    return {
        "value": value,
        "availability": availability,
        "dimension": dimension,
        "dimension_key": dimension_key,
        "observed_at": observed_at,
        "source_refs": source_refs,
        "period_start": "2026-08-01T00:00:00+00:00",
        "period_end": "2026-08-31T23:59:59.999999+00:00",
    }


def main():
    ok(
        "EI_828_DIMENSION_CONTRACT_PASS",
        DIMENSION_VERSION == "EXECUTIVE_KPI_DIMENSIONS/v1"
        and KPI_DIMENSIONS == (
            "GLOBAL",
            "CAMPAIGN",
            "CHANNEL",
            "CONTENT",
            "PROVIDER",
        ),
    )

    # GLOBAL
    global_result = aggregate_dimension_kpi(
        kpi_id="revenue",
        dimension="GLOBAL",
        dimension_key=None,
        aggregation_type="SUM",
        results=[
            member(
                100,
                "AVAILABLE",
                "GLOBAL",
                "GLOBAL",
                "2026-08-10T10:00:00+00:00",
                ["source-1"],
            ),
            member(
                200,
                "AVAILABLE",
                "GLOBAL",
                "GLOBAL",
                "2026-08-11T10:00:00+00:00",
                ["source-2"],
            ),
        ],
    )

    ok(
        "EI_828_GLOBAL_PASS",
        global_result["value"] == 300
        and global_result["dimension"] == "GLOBAL"
        and global_result["dimension_key"] == "GLOBAL",
    )

    # CAMPAIGN
    campaign_result = aggregate_dimension_kpi(
        kpi_id="revenue",
        dimension="CAMPAIGN",
        dimension_key="campaign-a",
        aggregation_type="SUM",
        results=[
            member(
                100,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-10T10:00:00+00:00",
                ["source-1"],
            ),
            member(
                200,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-11T10:00:00+00:00",
                ["source-2"],
            ),
        ],
    )

    ok(
        "EI_828_CAMPAIGN_PASS",
        campaign_result["value"] == 300
        and campaign_result["dimension_key"] == "campaign-a",
    )

    # CHANNEL
    channel_result = aggregate_dimension_kpi(
        kpi_id="reach",
        dimension="CHANNEL",
        dimension_key="facebook",
        aggregation_type="SUM",
        results=[
            member(
                1000,
                "AVAILABLE",
                "CHANNEL",
                "facebook",
                "2026-08-10T10:00:00+00:00",
                ["source-1"],
            ),
        ],
    )

    ok(
        "EI_828_CHANNEL_PASS",
        channel_result["value"] == 1000
        and channel_result["dimension_key"] == "facebook",
    )

    # CONTENT
    content_result = aggregate_dimension_kpi(
        kpi_id="clicks",
        dimension="CONTENT",
        dimension_key="content-001",
        aggregation_type="SUM",
        results=[
            member(
                25,
                "AVAILABLE",
                "CONTENT",
                "content-001",
                "2026-08-10T10:00:00+00:00",
                ["source-1"],
            ),
        ],
    )

    ok(
        "EI_828_CONTENT_PASS",
        content_result["value"] == 25,
    )

    # PROVIDER
    provider_result = aggregate_dimension_kpi(
        kpi_id="impressions",
        dimension="PROVIDER",
        dimension_key="meta",
        aggregation_type="SUM",
        results=[
            member(
                5000,
                "AVAILABLE",
                "PROVIDER",
                "meta",
                "2026-08-10T10:00:00+00:00",
                ["source-1"],
            ),
        ],
    )

    ok(
        "EI_828_PROVIDER_PASS",
        provider_result["value"] == 5000,
    )

    # Dimension isolation
    campaign_b = aggregate_dimension_kpi(
        kpi_id="revenue",
        dimension="CAMPAIGN",
        dimension_key="campaign-b",
        aggregation_type="SUM",
        results=[
            member(
                50,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-b",
                "2026-08-10T10:00:00+00:00",
                ["source-b"],
            ),
        ],
    )

    ok(
        "EI_828_DIMENSION_ISOLATION_PASS",
        campaign_result["value"] == 300
        and campaign_b["value"] == 50,
    )

    # GLOBAL key normalization
    ok(
        "EI_828_GLOBAL_KEY_NORMALIZATION_PASS",
        global_result["dimension_key"] == "GLOBAL",
    )

    # Missing key
    expect_error(
        "EI_828_MISSING_KEY_REJECTION_PASS",
        lambda: aggregate_dimension_kpi(
            kpi_id="revenue",
            dimension="CAMPAIGN",
            dimension_key=None,
            aggregation_type="SUM",
            results=[],
        ),
        "DIMENSION_KEY_REQUIRED",
    )

    # Invalid dimension
    expect_error(
        "EI_828_INVALID_DIMENSION_REJECTION_PASS",
        lambda: aggregate_dimension_kpi(
            kpi_id="revenue",
            dimension="REGION",
            dimension_key="bgc",
            aggregation_type="SUM",
            results=[],
        ),
        "DIMENSION_INVALID",
    )

    # Mixed dimension rejection
    expect_error(
        "EI_828_DIMENSION_MISMATCH_REJECTION_PASS",
        lambda: aggregate_dimension_kpi(
            kpi_id="revenue",
            dimension="CAMPAIGN",
            dimension_key="campaign-a",
            aggregation_type="SUM",
            results=[
                member(
                    100,
                    "AVAILABLE",
                    "CAMPAIGN",
                    "campaign-a",
                    "2026-08-10T10:00:00+00:00",
                    ["source-1"],
                ),
                member(
                    200,
                    "AVAILABLE",
                    "CHANNEL",
                    "facebook",
                    "2026-08-11T10:00:00+00:00",
                    ["source-2"],
                ),
            ],
        ),
        "DIMENSION_MISMATCH",
    )

    # SUM
    ok(
        "EI_828_SUM_PASS",
        campaign_result["value"] == 300,
    )

    # AVERAGE
    average = aggregate_dimension_kpi(
        kpi_id="revenue",
        dimension="CAMPAIGN",
        dimension_key="campaign-a",
        aggregation_type="AVERAGE",
        results=[
            member(
                100,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-10T10:00:00+00:00",
                ["source-1"],
            ),
            member(
                200,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-11T10:00:00+00:00",
                ["source-2"],
            ),
        ],
    )

    ok(
        "EI_828_AVERAGE_PASS",
        average["value"] == 150.0,
    )

    # COUNT
    counted = aggregate_dimension_kpi(
        kpi_id="revenue",
        dimension="CAMPAIGN",
        dimension_key="campaign-a",
        aggregation_type="COUNT",
        results=[
            member(
                100,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-10T10:00:00+00:00",
                ["source-1"],
            ),
            member(
                200,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-11T10:00:00+00:00",
                ["source-2"],
            ),
        ],
    )

    ok(
        "EI_828_COUNT_PASS",
        counted["value"] == 2,
    )

    # LATEST
    latest = aggregate_dimension_kpi(
        kpi_id="revenue",
        dimension="CAMPAIGN",
        dimension_key="campaign-a",
        aggregation_type="LATEST",
        results=[
            member(
                100,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-10T10:00:00+00:00",
                ["source-1"],
            ),
            member(
                200,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-11T10:00:00+00:00",
                ["source-2"],
            ),
        ],
    )

    ok(
        "EI_828_LATEST_PASS",
        latest["value"] == 200,
    )

    # UNKNOWN precedence
    unknown = aggregate_dimension_kpi(
        kpi_id="revenue",
        dimension="CAMPAIGN",
        dimension_key="campaign-a",
        aggregation_type="SUM",
        results=[
            member(
                100,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-10T10:00:00+00:00",
                ["source-1"],
            ),
            member(
                None,
                "UNKNOWN",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-11T10:00:00+00:00",
                ["source-2"],
            ),
        ],
    )

    ok(
        "EI_828_UNKNOWN_PRECEDENCE_PASS",
        unknown["value"] is None
        and unknown["availability"] == "UNKNOWN",
    )

    # INSUFFICIENT precedence
    insufficient = aggregate_dimension_kpi(
        kpi_id="revenue",
        dimension="CAMPAIGN",
        dimension_key="campaign-a",
        aggregation_type="SUM",
        results=[
            member(
                100,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-10T10:00:00+00:00",
                ["source-1"],
            ),
            member(
                None,
                "INSUFFICIENT_DATA",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-11T10:00:00+00:00",
                ["source-2"],
            ),
        ],
    )

    ok(
        "EI_828_INSUFFICIENT_PRECEDENCE_PASS",
        insufficient["value"] is None
        and insufficient["availability"] == "INSUFFICIENT_DATA",
    )

    # All NOT_AVAILABLE
    not_available = aggregate_dimension_kpi(
        kpi_id="revenue",
        dimension="CAMPAIGN",
        dimension_key="campaign-a",
        aggregation_type="SUM",
        results=[
            member(
                None,
                "NOT_AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-10T10:00:00+00:00",
                ["source-1"],
            ),
            member(
                None,
                "NOT_AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-11T10:00:00+00:00",
                ["source-2"],
            ),
        ],
    )

    ok(
        "EI_828_NOT_AVAILABLE_PASS",
        not_available["value"] is None
        and not_available["availability"] == "NOT_AVAILABLE",
    )

    # Zero preserved
    zero = aggregate_dimension_kpi(
        kpi_id="revenue",
        dimension="CAMPAIGN",
        dimension_key="campaign-a",
        aggregation_type="SUM",
        results=[
            member(
                0,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-10T10:00:00+00:00",
                ["zero-source"],
            ),
        ],
    )

    ok(
        "EI_828_ZERO_VALUE_PRESERVED_PASS",
        zero["value"] == 0
        and zero["availability"] == "AVAILABLE",
    )

    # Source refs
    ok(
        "EI_828_SOURCE_REFS_PASS",
        campaign_result["source_refs"] == [
            "source-1",
            "source-2",
        ],
    )

    dedup = aggregate_dimension_kpi(
        kpi_id="revenue",
        dimension="CAMPAIGN",
        dimension_key="campaign-a",
        aggregation_type="SUM",
        results=[
            member(
                100,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-10T10:00:00+00:00",
                ["same-source"],
            ),
            member(
                200,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-11T10:00:00+00:00",
                ["same-source"],
            ),
        ],
    )

    ok(
        "EI_828_SOURCE_REF_DEDUPLICATION_PASS",
        dedup["source_refs"] == ["same-source"],
    )

    # Determinism
    args = {
        "kpi_id": "revenue",
        "dimension": "CAMPAIGN",
        "dimension_key": "campaign-a",
        "aggregation_type": "SUM",
        "results": [
            member(
                100,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-10T10:00:00+00:00",
                ["source-1"],
            ),
            member(
                200,
                "AVAILABLE",
                "CAMPAIGN",
                "campaign-a",
                "2026-08-11T10:00:00+00:00",
                ["source-2"],
            ),
        ],
    }

    first = aggregate_dimension_kpi(**args)
    second = aggregate_dimension_kpi(**deepcopy(args))

    ok(
        "EI_828_DETERMINISTIC_DIMENSION_PASS",
        first == second,
    )

    # Input immutability
    immutable = deepcopy(args)
    original = deepcopy(immutable)

    aggregate_dimension_kpi(**immutable)

    ok(
        "EI_828_INPUT_IMMUTABILITY_PASS",
        immutable == original,
    )

    ok(
        "EI_828_NO_CROSS_DIMENSION_SYNTHESIS_PASS",
        campaign_result["dimension"] == "CAMPAIGN"
        and channel_result["dimension"] == "CHANNEL",
    )

    # No ratio recalculation
    expect_error(
        "EI_828_NO_RATIO_RECALCULATION_PASS",
        lambda: aggregate_dimension_kpi(
            kpi_id="conversion_rate",
            dimension="CAMPAIGN",
            dimension_key="campaign-a",
            aggregation_type="RATIO",
            results=[],
        ),
        "DIMENSION_AGGREGATION_TYPE_NOT_SUPPORTED",
    )

    import executive_kpi_dimensions as dimensions_module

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
        "EI_828_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(dimensions_module, name)
            for name in forbidden
        ),
    )

    print("EI_828_DIMENSION_GATE_PASS = True")


if __name__ == "__main__":
    main()
