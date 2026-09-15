from copy import deepcopy

from executive_kpi_health_freshness import (
    HEALTH_FRESHNESS_VERSION,
    enrich_kpi_health_freshness,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def base_snapshot():
    return {
        "snapshot_id": "snapshot-001",
        "kpi_id": "revenue",
        "value": 125000,
        "availability": "AVAILABLE",
        "lineage_status": "VALID",
        "evidence_fingerprint": "a" * 64,
        "source_refs": ["7-1:revenue-001"],
    }


def main():
    ok(
        "EI_8212_INTEGRATION_CONTRACT_PASS",
        HEALTH_FRESHNESS_VERSION
        == "EXECUTIVE_KPI_HEALTH_FRESHNESS/v1",
    )

    # FRESH
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-23T04:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_FRESH_PASS",
        result["freshness"] == "FRESH",
    )

    # STALE
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-21T05:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_STALE_PASS",
        result["freshness"] == "STALE",
    )

    # EXPIRED
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-10T05:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_EXPIRED_PASS",
        result["freshness"] == "EXPIRED",
    )

    # Missing timestamp
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at=None,
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_MISSING_TIMESTAMP_UNKNOWN_PASS",
        result["freshness"] == "UNKNOWN"
        and result["health_state"] == "UNKNOWN",
    )

    # Invalid timestamp
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="INVALID_TIMESTAMP",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_INVALID_TIMESTAMP_UNKNOWN_PASS",
        result["freshness"] == "UNKNOWN"
        and result["health_state"] == "UNKNOWN",
    )

    # Future timestamp
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-24T05:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_FUTURE_TIMESTAMP_UNKNOWN_PASS",
        result["freshness"] == "UNKNOWN"
        and result["health_state"] == "UNKNOWN",
    )

    # Missing evidence
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-23T04:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=False,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_MISSING_EVIDENCE_UNKNOWN_PASS",
        result["freshness"] == "UNKNOWN"
        and result["health_state"] == "UNKNOWN",
    )

    # Invalid lineage
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-23T04:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="MISMATCH",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_INVALID_LINEAGE_UNKNOWN_PASS",
        result["freshness"] == "UNKNOWN"
        and result["health_state"] == "UNKNOWN",
    )

    # HEALTHY
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-23T04:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_HEALTHY_PASS",
        result["health_state"] == "HEALTHY",
    )

    # WATCH partial
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-23T04:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="PARTIAL",
        confidence=0.95,
    )

    ok(
        "EI_8212_WATCH_PARTIAL_PASS",
        result["health_state"] == "WATCH",
    )

    # WATCH confidence
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-23T04:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.70,
    )

    ok(
        "EI_8212_WATCH_CONFIDENCE_PASS",
        result["health_state"] == "WATCH",
    )

    # WARNING confidence
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-23T04:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.40,
    )

    ok(
        "EI_8212_WARNING_CONFIDENCE_PASS",
        result["health_state"] == "WARNING",
    )

    # WARNING expired
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-10T05:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_WARNING_EXPIRED_PASS",
        result["freshness"] == "EXPIRED"
        and result["health_state"] == "WARNING",
    )

    # CRITICAL invalid quality
    result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-23T04:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="INVALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_CRITICAL_INVALID_PASS",
        result["health_state"] == "CRITICAL",
    )

    # UNKNOWN precedence
    unknown_snapshot = base_snapshot()
    unknown_snapshot["value"] = None

    result = enrich_kpi_health_freshness(
        snapshot=unknown_snapshot,
        observed_at="2026-08-23T04:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="INVALID",
        confidence=0.20,
    )

    ok(
        "EI_8212_UNKNOWN_PRECEDENCE_PASS",
        result["health_state"] == "UNKNOWN",
    )

    # Zero preserved
    zero_snapshot = base_snapshot()
    zero_snapshot["value"] = 0

    result = enrich_kpi_health_freshness(
        snapshot=zero_snapshot,
        observed_at="2026-08-23T04:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_ZERO_VALUE_PRESERVED_PASS",
        result["value"] == 0
        and result["health_state"] == "HEALTHY",
    )

    # None value unknown
    result = enrich_kpi_health_freshness(
        snapshot=unknown_snapshot,
        observed_at="2026-08-23T04:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_NONE_VALUE_UNKNOWN_PASS",
        result["value"] is None
        and result["health_state"] == "UNKNOWN",
    )

    # Snapshot immutability
    immutable_snapshot = base_snapshot()
    original = deepcopy(immutable_snapshot)

    enrich_kpi_health_freshness(
        snapshot=immutable_snapshot,
        observed_at="2026-08-23T04:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_SNAPSHOT_IMMUTABILITY_PASS",
        immutable_snapshot == original,
    )

    # Determinism
    kwargs = {
        "snapshot": base_snapshot(),
        "observed_at": "2026-08-23T04:00:00+00:00",
        "evaluated_at": "2026-08-23T05:00:00+00:00",
        "evidence_present": True,
        "lineage_status": "VALID",
        "quality": "VALID",
        "confidence": 0.95,
    }

    first = enrich_kpi_health_freshness(**kwargs)
    second = enrich_kpi_health_freshness(**deepcopy(kwargs))

    ok(
        "EI_8212_DETERMINISTIC_INTEGRATION_PASS",
        first == second,
    )

    # No synthetic refresh
    stale_result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-21T05:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_NO_SYNTHETIC_REFRESH_PASS",
        stale_result["freshness"] == "STALE",
    )

    # No health promotion
    warning_result = enrich_kpi_health_freshness(
        snapshot=base_snapshot(),
        observed_at="2026-08-10T05:00:00+00:00",
        evaluated_at="2026-08-23T05:00:00+00:00",
        evidence_present=True,
        lineage_status="VALID",
        quality="VALID",
        confidence=0.95,
    )

    ok(
        "EI_8212_NO_HEALTH_PROMOTION_PASS",
        warning_result["health_state"] == "WARNING"
        and warning_result["health_state"] != "HEALTHY",
    )

    import executive_kpi_health_freshness as integration_module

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
        "EI_8212_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(integration_module, name)
            for name in forbidden
        ),
    )

    print("EI_8212_HEALTH_FRESHNESS_GATE_PASS = True")


if __name__ == "__main__":
    main()
