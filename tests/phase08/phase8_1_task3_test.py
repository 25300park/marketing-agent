from datetime import datetime, timezone, timedelta

from executive_intelligence_store import ExecutiveIntelligenceStore
from executive_intelligence_service import ExecutiveIntelligenceService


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
    store = ExecutiveIntelligenceStore()
    service = ExecutiveIntelligenceService(store)

    now = datetime(2026, 8, 21, 10, 0, 0, tzinfo=timezone.utc)

    # ---------------------------------------------------------
    # Store initialization
    # ---------------------------------------------------------

    ok(
        "EI_803_STORE_INITIALIZATION_PASS",
        store.is_ready(),
    )

    # ---------------------------------------------------------
    # Metric Definition
    # ---------------------------------------------------------

    definition = service.register_metric_definition(
        {
            "metric_id": "revenue",
            "metric_name": "Revenue",
            "metric_type": "revenue",
            "unit": "PHP",
            "description": "Executive revenue metric",
            "source_type": "DERIVED",
        }
    )

    ok(
        "EI_803_METRIC_DEFINITION_STORE_PASS",
        definition["metric_id"] == "revenue"
        and definition["metric_type"] == "REVENUE"
        and definition["source_type"] == "DERIVED",
    )

    # ---------------------------------------------------------
    # Observation
    # ---------------------------------------------------------

    observation = service.record_metric_observation(
        {
            "observation_id": "obs-001",
            "metric_id": "revenue",
            "metric_value": 125000,
            "observed_at": "2026-08-21T09:00:00+00:00",
            "source_type": "DERIVED",
            "quality": "VALID",
            "confidence": 0.95,
        }
    )

    ok(
        "EI_803_OBSERVATION_STORE_PASS",
        observation["observation_id"] == "obs-001"
        and observation["metric_value"] == 125000.0,
    )

    # ---------------------------------------------------------
    # Latest Observation
    # ---------------------------------------------------------

    latest = service.latest_observation("revenue")

    ok(
        "EI_803_LATEST_OBSERVATION_PASS",
        latest["observation_id"] == "obs-001",
    )

    # ---------------------------------------------------------
    # KPI Snapshot
    # ---------------------------------------------------------

    snapshot = service.build_kpi_snapshot(
        "revenue",
        now=now,
    )

    ok(
        "EI_803_KPI_SNAPSHOT_BUILD_PASS",
        snapshot["metric_id"] == "revenue"
        and snapshot["metric_value"] == 125000.0
        and snapshot["health_state"] == "HEALTHY"
        and snapshot["freshness"] == "FRESH"
        and snapshot["observed_at"] == "2026-08-21T09:00:00+00:00",
    )

    # ---------------------------------------------------------
    # Health
    # ---------------------------------------------------------

    ok(
        "EI_803_HEALTH_EVALUATION_PASS",
        service.evaluate_health(
            {
                "quality": "VALID",
                "confidence": 0.95,
            }
        )
        == "HEALTHY"
        and service.evaluate_health(
            {
                "quality": "PARTIAL",
                "confidence": 0.95,
            }
        )
        == "WATCH"
        and service.evaluate_health(
            {
                "quality": "VALID",
                "confidence": 0.70,
            }
        )
        == "WATCH"
        and service.evaluate_health(
            {
                "quality": "VALID",
                "confidence": 0.30,
            }
        )
        == "WARNING"
        and service.evaluate_health(
            {
                "quality": "INVALID",
                "confidence": 1.0,
            }
        )
        == "CRITICAL",
    )

    # ---------------------------------------------------------
    # Freshness
    # ---------------------------------------------------------

    ok(
        "EI_803_FRESHNESS_EVALUATION_PASS",
        service.evaluate_freshness(
            "2026-08-21T09:00:00+00:00",
            now=now,
        )
        == "FRESH"
        and service.evaluate_freshness(
            "2026-08-20T09:00:00+00:00",
            now=now,
        )
        == "STALE"
        and service.evaluate_freshness(
            "2026-08-13T09:00:00+00:00",
            now=now,
        )
        == "EXPIRED"
        and service.evaluate_freshness(
            "2026-08-21T11:00:00+00:00",
            now=now,
        )
        == "UNKNOWN",
    )

    # ---------------------------------------------------------
    # Readiness
    # ---------------------------------------------------------

    ok(
        "EI_803_READINESS_EVALUATION_PASS",
        service.evaluate_readiness(
            "HEALTHY",
            "FRESH",
            has_observation=True,
        )["readiness"]
        == "READY"
        and service.evaluate_readiness(
            "WATCH",
            "FRESH",
            has_observation=True,
        )["readiness"]
        == "DEGRADED"
        and service.evaluate_readiness(
            "WARNING",
            "FRESH",
            has_observation=True,
        )["readiness"]
        == "DEGRADED"
        and service.evaluate_readiness(
            "HEALTHY",
            "STALE",
            has_observation=True,
        )["readiness"]
        == "DEGRADED"
        and service.evaluate_readiness(
            "HEALTHY",
            "EXPIRED",
            has_observation=True,
        )["readiness"]
        == "STALE"
        and service.evaluate_readiness(
            "CRITICAL",
            "FRESH",
            has_observation=True,
        )["readiness"]
        == "BLOCKED"
        and service.evaluate_readiness(
            "UNKNOWN",
            "FRESH",
            has_observation=True,
        )["readiness"]
        == "UNKNOWN"
        and service.evaluate_readiness(
            "HEALTHY",
            "FRESH",
            has_observation=False,
        )["readiness"]
        == "INCOMPLETE",
    )

    # ---------------------------------------------------------
    # Incomplete data
    # ---------------------------------------------------------

    ok(
        "EI_803_INCOMPLETE_DATA_PASS",
        service.build_executive_snapshot(
            "missing_metric",
            now=now,
        )["readiness"]
        == "INCOMPLETE",
    )

    # ---------------------------------------------------------
    # Stale data
    # ---------------------------------------------------------

    service.register_metric_definition(
        {
            "metric_id": "stale_metric",
            "metric_name": "Stale Metric",
            "metric_type": "reach",
            "unit": "COUNT",
            "description": "Stale test metric",
            "source_type": "DERIVED",
        }
    )

    service.record_metric_observation(
        {
            "observation_id": "obs-stale",
            "metric_id": "stale_metric",
            "metric_value": 100,
            "observed_at": "2026-08-19T09:00:00+00:00",
            "source_type": "DERIVED",
            "quality": "VALID",
            "confidence": 0.95,
        }
    )


    stale_snapshot = service.build_kpi_snapshot(
        "stale_metric",
        now=now,
    )

    ok(
        "EI_803_STALE_DATA_PASS",
        stale_snapshot["freshness"] == "STALE"
        and stale_snapshot["readiness"] == "DEGRADED",
    )

    # ---------------------------------------------------------
    # Expired data
    # ---------------------------------------------------------

    service.register_metric_definition(
        {
            "metric_id": "expired_metric",
            "metric_name": "Expired Metric",
            "metric_type": "reach",
            "unit": "COUNT",
            "description": "Expired test metric",
            "source_type": "DERIVED",
        }
    )

    service.record_metric_observation(
        {
            "observation_id": "obs-expired",
            "metric_id": "expired_metric",
            "metric_value": 100,
            "observed_at": "2026-08-01T09:00:00+00:00",
            "source_type": "DERIVED",
            "quality": "VALID",
            "confidence": 0.95,
        }
    )

    expired_snapshot = service.build_kpi_snapshot(
        "expired_metric",
        now=now,
    )

    ok(
        "EI_803_EXPIRED_DATA_PASS",
        expired_snapshot["freshness"] == "EXPIRED"
        and expired_snapshot["readiness"] == "STALE",
    )

    # ---------------------------------------------------------
    # Unknown data
    # ---------------------------------------------------------

    service.register_metric_definition(
        {
            "metric_id": "unknown_metric",
            "metric_name": "Unknown Metric",
            "metric_type": "reach",
            "unit": "COUNT",
            "description": "Unknown test metric",
            "source_type": "DERIVED",
        }
    )

    service.record_metric_observation(
        {
            "observation_id": "obs-unknown",
            "metric_id": "unknown_metric",
            "metric_value": 100,
            "observed_at": "INVALID_TIMESTAMP",
            "source_type": "DERIVED",
            "quality": "VALID",
            "confidence": 0.95,
        }
    )

    unknown_snapshot = service.build_kpi_snapshot(
        "unknown_metric",
        now=now,
    )

    ok(
        "EI_803_UNKNOWN_DATA_PASS",
        unknown_snapshot["freshness"] == "UNKNOWN"
        and unknown_snapshot["readiness"] == "UNKNOWN",
    )

    # ---------------------------------------------------------
    # Determinism
    # ---------------------------------------------------------

    snapshot_a = service.build_kpi_snapshot(
        "revenue",
        now=now,
    )

    snapshot_b = service.build_kpi_snapshot(
        "revenue",
        now=now,
    )

    ok(
        "EI_803_DETERMINISTIC_SNAPSHOT_PASS",
        snapshot_a == snapshot_b,
    )

    # ---------------------------------------------------------
    # Evidence
    # ---------------------------------------------------------

    evidence = service.link_evidence(
        {
            "evidence_id": "evidence-001",
            "source_type": "INTERNAL",
            "source_ref": "metric:revenue",
            "linked_at": "2026-08-21T10:00:00+00:00",
        }
    )

    ok(
        "EI_803_EVIDENCE_LINK_PASS",
        evidence["evidence_id"] == "evidence-001",
        )

    # ---------------------------------------------------------
    # Secret protection
    # ---------------------------------------------------------

    expect_error(
        "EI_803_SECRET_DATA_REJECTION_PASS",
        lambda: service.link_evidence(
            {
                "evidence_id": "secret-evidence",
                "source_type": "INTERNAL",
                "source_ref": "access_token=SECRET",
                "linked_at": "2026-08-21T10:00:00+00:00",
            }
        ),
        "EVIDENCE_SOURCE_REF_SECRET_FORBIDDEN",
    )

    # ---------------------------------------------------------
    # No external execution
    # ---------------------------------------------------------

    ok(
        "EI_803_NO_EXTERNAL_EXECUTION_PASS",
        not hasattr(service, "execute")
        and not hasattr(service, "publish")
        and not hasattr(service, "activate_provider"),
    )

    print("EI_803_AGGREGATION_GATE_PASS = True")


if __name__ == "__main__":
    main()
