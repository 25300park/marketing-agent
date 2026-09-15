from src.foundations.executive_intelligence_contracts import (
    VERSION,
    HEALTH_STATES,
    FRESHNESS_STATES,
    READINESS_STATES,
    EXECUTIVE_METRIC_DEFINITION_FIELDS,
    EXECUTIVE_METRIC_OBSERVATION_FIELDS,
    EXECUTIVE_KPI_SNAPSHOT_FIELDS,
    EXECUTIVE_EVIDENCE_LINK_FIELDS,
    EXECUTIVE_READINESS_FIELDS,
    validate_health_state,
    validate_freshness_state,
    validate_readiness_state,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def main():
    # Contract existence / version
    ok(
        "EI_801_CONTRACTS_PASS",
        VERSION == "EXECUTIVE_INTELLIGENCE_DATA_FOUNDATION/v1",
    )

    # Metric contracts
    ok(
        "EI_801_METRIC_MODEL_PASS",
        set(EXECUTIVE_METRIC_DEFINITION_FIELDS) >= {
            "metric_id",
            "metric_name",
            "metric_type",
            "unit",
            "description",
            "source_type",
        }
        and set(EXECUTIVE_METRIC_OBSERVATION_FIELDS) >= {
            "observation_id",
            "metric_id",
            "metric_value",
            "observed_at",
            "source_type",
            "quality",
            "confidence",
        },
    )

    # Health / freshness / readiness dimensions + evidence
    ok(
        "EI_801_DIMENSION_MODEL_PASS",
        HEALTH_STATES == (
            "HEALTHY",
            "WATCH",
            "WARNING",
            "CRITICAL",
            "UNKNOWN",
        )
        and FRESHNESS_STATES == (
            "FRESH",
            "STALE",
            "EXPIRED",
            "UNKNOWN",
        )
        and READINESS_STATES == (
            "READY",
            "DEGRADED",
            "BLOCKED",
            "STALE",
            "UNKNOWN",
            "INCOMPLETE",
        )
        and set(EXECUTIVE_EVIDENCE_LINK_FIELDS) >= {
            "evidence_id",
            "source_type",
            "source_ref",
            "linked_at",
        }
        and validate_health_state("healthy") == "HEALTHY"
        and validate_freshness_state("fresh") == "FRESH"
        and validate_readiness_state("ready") == "READY",
    )

    # KPI snapshot
    ok(
        "EI_801_KPI_SNAPSHOT_PASS",
        set(EXECUTIVE_KPI_SNAPSHOT_FIELDS) >= {
            "snapshot_id",
            "metric_id",
            "metric_value",
            "health_state",
            "freshness",
            "observed_at",
        }
        and set(EXECUTIVE_READINESS_FIELDS) >= {
            "readiness",
            "reason",
            "evaluated_at",
        },
    )


if __name__ == "__main__":
    main()
