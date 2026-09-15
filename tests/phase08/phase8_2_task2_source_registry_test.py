from copy import deepcopy

from executive_kpi_source_registry import (
    SOURCE_PRIORITIES,
    ALLOWED_SOURCE_PHASES,
    ExecutiveKPISourceRegistry,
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
        "EI_822_SOURCE_REGISTRY_CONTRACT_PASS",
        SOURCE_PRIORITIES == (
            "PRIMARY",
            "SECONDARY",
            "SUPPORTING",
        )
        and "7-1" in ALLOWED_SOURCE_PHASES
        and "7-12" in ALLOWED_SOURCE_PHASES
        and "DERIVED" in ALLOWED_SOURCE_PHASES,
    )

    registry = ExecutiveKPISourceRegistry()

    revenue_binding = {
        "kpi_id": "revenue",
        "source_phase": "7-1",
        "source_domain": "LIVE_OUTCOME",
        "source_metric": "revenue",
        "required": True,
        "priority": "PRIMARY",
        "aggregation_type": "SUM",
    }

    registry.register(revenue_binding)

    ok(
        "EI_822_REGISTERED_KPI_PASS",
        len(registry.get("revenue")) == 1,
    )

    ok(
        "EI_822_PRIMARY_SOURCE_PASS",
        registry.primary("revenue")["source_phase"] == "7-1"
        and registry.primary("revenue")["source_domain"] == "LIVE_OUTCOME",
    )

    leads_primary = {
        "kpi_id": "leads",
        "source_phase": "7-1",
        "source_domain": "LIVE_OUTCOME",
        "source_metric": "leads",
        "required": True,
        "priority": "PRIMARY",
        "aggregation_type": "SUM",
    }

    leads_secondary = {
        "kpi_id": "leads",
        "source_phase": "7-2",
        "source_domain": "ATTRIBUTION",
        "source_metric": "leads",
        "required": False,
        "priority": "SECONDARY",
        "aggregation_type": "SUM",
    }

    registry.register(leads_primary)
    registry.register(leads_secondary)

    leads_sources = registry.get("leads")

    ok(
        "EI_822_SECONDARY_SOURCE_PASS",
        len(leads_sources) == 2
        and any(
            item["priority"] == "SECONDARY"
            and item["source_phase"] == "7-2"
            for item in leads_sources
        ),
    )

    derived = {
        "kpi_id": "conversion_rate",
        "source_phase": "DERIVED",
        "source_domain": "DERIVED",
        "source_metric": "leads+conversions",
        "required": True,
        "priority": "PRIMARY",
        "aggregation_type": "RATIO",
    }

    registry.register(derived)

    ok(
        "EI_822_DERIVED_KPI_PASS",
        registry.primary("conversion_rate")["source_phase"] == "DERIVED"
        and registry.primary("conversion_rate")["source_metric"]
        == "leads+conversions",
    )

    ok(
        "EI_822_UNKNOWN_KPI_PASS",
        registry.get("unknown_metric") == []
        and registry.primary("unknown_metric") is None,
    )

    required = registry.primary("revenue")

    ok(
        "EI_822_REQUIRED_SOURCE_PASS",
        required["required"] is True,
    )

    expect_error(
        "EI_822_PRIMARY_CONFLICT_REJECTION_PASS",
        lambda: registry.register(
            {
                "kpi_id": "revenue",
                "source_phase": "7-2",
                "source_domain": "ATTRIBUTION",
                "source_metric": "revenue",
                "required": True,
                "priority": "PRIMARY",
                "aggregation_type": "SUM",
            }
        ),
        "SOURCE_REGISTRY_PRIMARY_CONFLICT",
    )

    ok(
        "EI_822_PHASE7_ONLY_SOURCE_PASS",
        all(
            phase.startswith("7-") or phase == "DERIVED"
            for phase in ALLOWED_SOURCE_PHASES
        ),
    )

    expect_error(
        "EI_822_PHASE6_SOURCE_REJECTION_PASS",
        lambda: registry.register(
            {
                "kpi_id": "provider_health",
                "source_phase": "6-8",
                "source_domain": "PRODUCTION_HEALTH",
                "source_metric": "health",
                "required": True,
                "priority": "PRIMARY",
                "aggregation_type": "LATEST",
            }
        ),
        "SOURCE_PHASE_INVALID",
    )

    ok(
        "EI_822_SOURCE_PRIORITY_PASS",
        registry.primary("leads")["priority"] == "PRIMARY",
    )

    ok(
        "EI_822_SOURCE_AGGREGATION_BINDING_PASS",
        registry.primary("conversion_rate")["aggregation_type"] == "RATIO"
        and registry.primary("revenue")["aggregation_type"] == "SUM",
    )

    before = registry.get("leads")
    after = registry.get("leads")

    ok(
        "EI_822_DETERMINISTIC_REGISTRY_PASS",
        before == after,
    )

    source_input = {
        "kpi_id": "qualified_leads",
        "source_phase": "7-7",
        "source_domain": "AUDIENCE_LEAD_QUALITY",
        "source_metric": "qualified_leads",
        "required": True,
        "priority": "PRIMARY",
        "aggregation_type": "SUM",
    }

    original = deepcopy(source_input)

    registry.register(source_input)

    ok(
        "EI_822_INPUT_IMMUTABILITY_PASS",
        source_input == original,
    )

    ok(
        "EI_822_NO_SOURCE_INFERENCE_PASS",
        registry.get("not_registered") == [],
    )

    forbidden = (
        "save_phase7",
        "write_phase7",
        "update_phase7",
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
    )

    ok(
        "EI_822_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(registry, name)
            for name in forbidden
        ),
    )

    print("EI_822_SOURCE_REGISTRY_GATE_PASS = True")


if __name__ == "__main__":
    main()
