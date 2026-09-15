from copy import deepcopy

from src.foundations.executive_kpi_read_model import (
    READ_MODEL_VERSION,
    build_executive_kpi_read_model,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def sample_item(
    *,
    snapshot_id,
    kpi_id,
    value,
    availability,
    dimension,
    dimension_key,
    freshness,
    health_state,
    lineage_status,
    source_refs,
    period_start="2026-08-01T00:00:00+00:00",
    period_end="2026-08-31T23:59:59.999999+00:00",
):
    return {
        "snapshot_id": snapshot_id,
        "kpi_id": kpi_id,
        "value": value,
        "unit": "COUNT",
        "availability": availability,
        "dimension": dimension,
        "dimension_key": dimension_key,
        "period_start": period_start,
        "period_end": period_end,
        "freshness": freshness,
        "health_state": health_state,
        "lineage_status": lineage_status,
        "evidence_fingerprint": "a" * 64,
        "source_refs": source_refs,
        "observed_at": "2026-08-23T04:00:00+00:00",
        "evaluated_at": "2026-08-23T05:00:00+00:00",
    }


def main():
    ok(
        "EI_8213_READ_MODEL_CONTRACT_PASS",
        READ_MODEL_VERSION == "EXECUTIVE_KPI_READ_MODEL/v1",
    )

    revenue = sample_item(
        snapshot_id="snapshot-revenue",
        kpi_id="revenue",
        value=125000,
        availability="AVAILABLE",
        dimension="GLOBAL",
        dimension_key="GLOBAL",
        freshness="FRESH",
        health_state="HEALTHY",
        lineage_status="VALID",
        source_refs=["7-1:revenue"],
    )

    leads = sample_item(
        snapshot_id="snapshot-leads",
        kpi_id="leads",
        value=20,
        availability="AVAILABLE",
        dimension="CHANNEL",
        dimension_key="facebook",
        freshness="STALE",
        health_state="WARNING",
        lineage_status="VALID",
        source_refs=["7-1:leads"],
    )

    unknown = sample_item(
        snapshot_id="snapshot-unknown",
        kpi_id="qualified_leads",
        value=None,
        availability="UNKNOWN",
        dimension="CHANNEL",
        dimension_key="facebook",
        freshness="UNKNOWN",
        health_state="UNKNOWN",
        lineage_status="MISMATCH",
        source_refs=["7-7:qualified"],
    )

    # Single KPI projection
    model = build_executive_kpi_read_model(
        [revenue]
    )

    ok(
        "EI_8213_SINGLE_KPI_PROJECTION_PASS",
        len(model["items"]) == 1
        and model["items"][0]["kpi_id"] == "revenue",
    )

    # Multi KPI projection
    model = build_executive_kpi_read_model(
        [revenue, leads, unknown]
    )

    ok(
        "EI_8213_MULTI_KPI_PROJECTION_PASS",
        len(model["items"]) == 3,
    )

    # Summary
    ok(
        "EI_8213_SUMMARY_PASS",
        model["summary"]["total_kpis"] == 3,
    )

    ok(
        "EI_8213_AVAILABILITY_COUNTS_PASS",
        model["summary"]["available_kpis"] == 2
        and model["summary"]["unknown_kpis"] == 1
        and model["summary"]["not_available_kpis"] == 0
        and model["summary"]["insufficient_kpis"] == 0,
    )

    ok(
        "EI_8213_HEALTH_COUNTS_PASS",
        model["summary"]["healthy_kpis"] == 1
        and model["summary"]["warning_kpis"] == 1
        and model["summary"]["unknown_health_kpis"] == 1,
    )

    ok(
        "EI_8213_FRESHNESS_COUNTS_PASS",
        model["summary"]["fresh_kpis"] == 1
        and model["summary"]["stale_kpis"] == 1
        and model["summary"]["unknown_freshness_kpis"] == 1,
    )

    # KPI filter
    filtered = build_executive_kpi_read_model(
        [revenue, leads, unknown],
        filters={"kpi_id": "revenue"},
    )

    ok(
        "EI_8213_KPI_FILTER_PASS",
        len(filtered["items"]) == 1
        and filtered["items"][0]["kpi_id"] == "revenue",
    )

    # Dimension filter
    filtered = build_executive_kpi_read_model(
        [revenue, leads, unknown],
        filters={"dimension": "CHANNEL"},
    )

    ok(
        "EI_8213_DIMENSION_FILTER_PASS",
        len(filtered["items"]) == 2
        and all(
            item["dimension"] == "CHANNEL"
            for item in filtered["items"]
        ),
    )

    # Dimension key filter
    filtered = build_executive_kpi_read_model(
        [revenue, leads, unknown],
        filters={"dimension_key": "facebook"},
    )

    ok(
        "EI_8213_DIMENSION_KEY_FILTER_PASS",
        len(filtered["items"]) == 2,
    )

    # Health filter
    filtered = build_executive_kpi_read_model(
        [revenue, leads, unknown],
        filters={"health_state": "WARNING"},
    )

    ok(
        "EI_8213_HEALTH_FILTER_PASS",
        len(filtered["items"]) == 1
        and filtered["items"][0]["kpi_id"] == "leads",
    )

    # Freshness filter
    filtered = build_executive_kpi_read_model(
        [revenue, leads, unknown],
        filters={"freshness": "UNKNOWN"},
    )

    ok(
        "EI_8213_FRESHNESS_FILTER_PASS",
        len(filtered["items"]) == 1
        and filtered["items"][0]["kpi_id"]
        == "qualified_leads",
    )

    # Zero preserved
    zero_item = sample_item(
        snapshot_id="snapshot-zero",
        kpi_id="conversions",
        value=0,
        availability="AVAILABLE",
        dimension="GLOBAL",
        dimension_key="GLOBAL",
        freshness="FRESH",
        health_state="HEALTHY",
        lineage_status="VALID",
        source_refs=["7-1:conversions"],
    )

    zero_model = build_executive_kpi_read_model(
        [zero_item]
    )

    ok(
        "EI_8213_ZERO_VALUE_PRESERVED_PASS",
        zero_model["items"][0]["value"] == 0,
    )

    # None preserved
    unknown_model = build_executive_kpi_read_model(
        [unknown]
    )

    ok(
        "EI_8213_NONE_VALUE_PRESERVED_PASS",
        unknown_model["items"][0]["value"] is None,
    )

    ok(
        "EI_8213_UNKNOWN_PRESERVED_PASS",
        unknown_model["items"][0]["availability"] == "UNKNOWN"
        and unknown_model["items"][0]["health_state"] == "UNKNOWN"
        and unknown_model["items"][0]["freshness"] == "UNKNOWN",
    )

    # Lineage preserved
    ok(
        "EI_8213_LINEAGE_PRESERVED_PASS",
        unknown_model["items"][0]["lineage_status"] == "MISMATCH",
    )

    # Source refs preserved
    ok(
        "EI_8213_SOURCE_REFS_PRESERVED_PASS",
        model["items"][0]["source_refs"]
        or model["items"][1]["source_refs"]
        or model["items"][2]["source_refs"],
    )

    # Deterministic order
    first = build_executive_kpi_read_model(
        [revenue, leads, unknown]
    )

    second = build_executive_kpi_read_model(
        [unknown, revenue, leads]
    )

    ok(
        "EI_8213_DETERMINISTIC_ORDER_PASS",
        first == second,
    )

    # Input immutability
    immutable = [
        deepcopy(revenue),
        deepcopy(leads),
        deepcopy(unknown),
    ]
    original = deepcopy(immutable)

    build_executive_kpi_read_model(immutable)

    ok(
        "EI_8213_INPUT_IMMUTABILITY_PASS",
        immutable == original,
    )

    # No KPI recalculation
    ok(
        "EI_8213_NO_KPI_RECALCULATION_PASS",
        build_executive_kpi_read_model(
            [revenue]
        )["items"][0]["value"] == 125000,
    )

    # No health promotion
    ok(
        "EI_8213_NO_HEALTH_PROMOTION_PASS",
        build_executive_kpi_read_model(
            [leads]
        )["items"][0]["health_state"] == "WARNING",
    )

    # No synthetic refresh
    ok(
        "EI_8213_NO_SYNTHETIC_REFRESH_PASS",
        build_executive_kpi_read_model(
            [leads]
        )["items"][0]["freshness"] == "STALE",
    )

    import src.foundations.executive_kpi_read_model as read_model_module

    forbidden = (
        "write_phase7",
        "update_phase7",
        "save_phase7",
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
        "calculate_ratio",
        "calculate_roas",
        "calculate_cpl",
    )

    ok(
        "EI_8213_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(read_model_module, name)
            for name in forbidden
        ),
    )

    print("EI_8213_READ_MODEL_GATE_PASS = True")


if __name__ == "__main__":
    main()
