from src.foundations.executive_intelligence_contracts import (
    validate_metric_definition,
    validate_metric_observation,
    validate_kpi_snapshot,
    validate_evidence_link,
    validate_readiness,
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
    metric_definition = {
        "metric_id": "revenue",
        "metric_name": "Revenue",
        "metric_type": "revenue",
        "unit": "PHP",
        "description": "Executive revenue metric",
        "source_type": "DERIVED",
    }

    normalized_definition = validate_metric_definition(metric_definition)

    ok(
        "EI_802_METRIC_DEFINITION_VALIDATION_PASS",
        normalized_definition["metric_id"] == "revenue"
        and normalized_definition["metric_name"] == "Revenue"
        and normalized_definition["metric_type"] == "REVENUE"
        and normalized_definition["source_type"] == "DERIVED",
    )

    metric_observation = {
        "observation_id": "obs-001",
        "metric_id": "revenue",
        "metric_value": 125000.0,
        "observed_at": "2026-08-21T10:00:00+00:00",
        "source_type": "derived",
        "quality": "valid",
        "confidence": 0.95,
    }

    normalized_observation = validate_metric_observation(metric_observation)

    ok(
        "EI_802_METRIC_OBSERVATION_VALIDATION_PASS",
        normalized_observation["source_type"] == "DERIVED"
        and normalized_observation["quality"] == "VALID"
        and normalized_observation["metric_value"] == 125000.0
        and normalized_observation["confidence"] == 0.95,
    )

    kpi_snapshot = {
        "snapshot_id": "snapshot-001",
        "metric_id": "revenue",
        "metric_value": 125000,
        "health_state": "healthy",
        "freshness": "fresh",
        "observed_at": "2026-08-21T10:00:00+00:00",
    }

    normalized_snapshot = validate_kpi_snapshot(kpi_snapshot)

    ok(
        "EI_802_KPI_SNAPSHOT_VALIDATION_PASS",
        normalized_snapshot["health_state"] == "HEALTHY"
        and normalized_snapshot["freshness"] == "FRESH"
        and normalized_snapshot["metric_value"] == 125000.0,
    )

    evidence_link = {
        "evidence_id": "evidence-001",
        "source_type": "PHASE7",
        "source_ref": "phase7_12_final_gate",
        "linked_at": "2026-08-21T10:00:00+00:00",
    }

    normalized_evidence = validate_evidence_link(evidence_link)

    ok(
        "EI_802_EVIDENCE_LINK_VALIDATION_PASS",
        normalized_evidence["evidence_id"] == "evidence-001"
        and normalized_evidence["source_type"] == "PHASE7"
        and normalized_evidence["source_ref"] == "phase7_12_final_gate",
    )

    readiness = {
        "readiness": "ready",
        "reason": "All required executive intelligence inputs are available",
        "evaluated_at": "2026-08-21T10:00:00+00:00",
    }

    normalized_readiness = validate_readiness(readiness)

    ok(
        "EI_802_READINESS_VALIDATION_PASS",
        normalized_readiness["readiness"] == "READY",
    )

    ok(
        "EI_802_NORMALIZATION_PASS",
        validate_metric_definition(
            {
                "metric_id": "x",
                "metric_name": "X",
                "metric_type": "revenue",
                "unit": "php",
                "description": "",
                "source_type": "derived",
            }
        )["metric_type"]
        == "REVENUE"
    )

    expect_error(
        "EI_802_INVALID_METRIC_VALUE_REJECTION_PASS",
        lambda: validate_metric_observation(
            {
                "observation_id": "obs-invalid",
                "metric_id": "revenue",
                "metric_value": -1,
                "observed_at": "2026-08-21T10:00:00+00:00",
                "source_type": "DERIVED",
                "quality": "VALID",
                "confidence": 0.95,
            }
        ),
        "METRIC_VALUE_INVALID",
    )

    expect_error(
        "EI_802_INVALID_CONFIDENCE_REJECTION_PASS",
        lambda: validate_metric_observation(
            {
                "observation_id": "obs-invalid",
                "metric_id": "revenue",
                "metric_value": 100,
                "observed_at": "2026-08-21T10:00:00+00:00",
                "source_type": "DERIVED",
                "quality": "VALID",
                "confidence": 1.5,
            }
        ),
        "METRIC_CONFIDENCE_INVALID",
    )

    expect_error(
        "EI_802_INVALID_HEALTH_REJECTION_PASS",
        lambda: validate_kpi_snapshot(
            {
                "snapshot_id": "snapshot-invalid",
                "metric_id": "revenue",
                "metric_value": 100,
                "health_state": "INVALID",
                "freshness": "FRESH",
                "observed_at": "2026-08-21T10:00:00+00:00",
            }
        ),
        "INVALID_HEALTH_STATE",
    )

    expect_error(
        "EI_802_SECRET_EVIDENCE_REJECTION_PASS",
        lambda: validate_evidence_link(
            {
                "evidence_id": "evidence-secret",
                "source_type": "INTERNAL",
                "source_ref": "api_key=SECRET_VALUE",
                "linked_at": "2026-08-21T10:00:00+00:00",
            }
        ),
        "EVIDENCE_SOURCE_REF_SECRET_FORBIDDEN",
    )

    expect_error(
        "EI_802_MISSING_READINESS_REJECTION_PASS",
        lambda: validate_readiness(
            {
                "readiness": "READY",
                "reason": "",
                "evaluated_at": "",
            }
        ),
        "READINESS_EVALUATED_AT_REQUIRED",
    )

    print("EI_802_CONTRACT_VALIDATION_PASS = True")
    print("EI_802_CONTRACT_VALIDATION_GATE_PASS = True")


if __name__ == "__main__":
    main()
