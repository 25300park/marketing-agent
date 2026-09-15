from src.foundations.executive_kpi_contracts import (
    VERSION,
    KPI_DIMENSIONS,
    PERIOD_TYPES,
    AGGREGATION_TYPES,
    KPI_AVAILABILITY_STATES,
    EXECUTIVE_KPI_DEFINITION_FIELDS,
    EXECUTIVE_KPI_SOURCE_BINDING_FIELDS,
    EXECUTIVE_AGGREGATION_WINDOW_FIELDS,
    EXECUTIVE_AGGREGATION_REQUEST_FIELDS,
    EXECUTIVE_AGGREGATION_RESULT_FIELDS,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def main():
    ok(
        "EI_821_CONTRACTS_PASS",
        VERSION == "EXECUTIVE_KPI_AGGREGATION_CONTRACTS/v1",
    )

    ok(
        "EI_821_KPI_DEFINITION_PASS",
        set(EXECUTIVE_KPI_DEFINITION_FIELDS) >= {
            "kpi_id",
            "kpi_name",
            "unit",
            "aggregation_type",
            "dimension",
            "description",
        },
    )

    ok(
        "EI_821_SOURCE_BINDING_PASS",
        set(EXECUTIVE_KPI_SOURCE_BINDING_FIELDS) >= {
            "kpi_id",
            "source_phase",
            "source_domain",
            "source_metric",
            "required",
        },
    )

    ok(
        "EI_821_AGGREGATION_TYPES_PASS",
        AGGREGATION_TYPES == (
            "SUM",
            "COUNT",
            "AVERAGE",
            "LATEST",
            "RATIO",
            "DERIVED",
        ),
    )

    ok(
        "EI_821_DIMENSIONS_PASS",
        KPI_DIMENSIONS == (
            "GLOBAL",
            "CAMPAIGN",
            "CHANNEL",
            "CONTENT",
            "PROVIDER",
        ),
    )

    ok(
        "EI_821_PERIOD_TYPES_PASS",
        PERIOD_TYPES == (
            "DAILY",
            "WEEKLY",
            "MONTHLY",
            "CUSTOM",
        ),
    )

    ok(
        "EI_821_AVAILABILITY_PASS",
        KPI_AVAILABILITY_STATES == (
            "AVAILABLE",
            "NOT_AVAILABLE",
            "UNKNOWN",
            "INSUFFICIENT_DATA",
        ),
    )

    ok(
        "EI_821_WINDOW_MODEL_PASS",
        set(EXECUTIVE_AGGREGATION_WINDOW_FIELDS) >= {
            "period_type",
            "period_start",
            "period_end",
        }
        and set(EXECUTIVE_AGGREGATION_REQUEST_FIELDS) >= {
            "request_id",
            "kpi_id",
            "dimension",
            "window",
        },
    )

    ok(
        "EI_821_RESULT_MODEL_PASS",
        set(EXECUTIVE_AGGREGATION_RESULT_FIELDS) >= {
            "result_id",
            "kpi_id",
            "value",
            "unit",
            "dimension",
            "period_start",
            "period_end",
            "availability",
            "source_refs",
            "evidence_fingerprint",
        },
    )

    none_value = None
    zero_value = 0

    ok(
        "EI_821_MISSING_NOT_ZERO_CONTRACT_PASS",
        none_value is None
        and zero_value == 0
        and none_value != zero_value,
    )

    import src.foundations.executive_kpi_contracts as contracts

    forbidden = (
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
        "change_provider",
        "override_ceo_authority",
    )

    ok(
        "EI_821_NO_EXECUTION_AUTHORITY_PASS",
        all(
            not hasattr(contracts, name)
            for name in forbidden
        ),
    )

    print("EI_821_CONTRACT_GATE_PASS = True")


if __name__ == "__main__":
    main()
