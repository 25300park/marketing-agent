from copy import deepcopy

from src.api.executive_kpi_api import (
    KPI_API_VERSION,
    KPI_API_ROUTES,
    ExecutiveKPIAPI,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


class FakeReadModel:
    def __init__(self):
        self.items = [
            {
                "snapshot_id": "snapshot-revenue",
                "kpi_id": "revenue",
                "value": 125000,
                "unit": "PHP",
                "availability": "AVAILABLE",
                "dimension": "GLOBAL",
                "dimension_key": "GLOBAL",
                "freshness": "FRESH",
                "health_state": "HEALTHY",
                "lineage_status": "VALID",
                "source_refs": ["7-1:revenue"],
            },
            {
                "snapshot_id": "snapshot-leads",
                "kpi_id": "leads",
                "value": 20,
                "unit": "COUNT",
                "availability": "AVAILABLE",
                "dimension": "CHANNEL",
                "dimension_key": "facebook",
                "freshness": "STALE",
                "health_state": "WARNING",
                "lineage_status": "VALID",
                "source_refs": ["7-1:leads"],
            },
            {
                "snapshot_id": "snapshot-unknown",
                "kpi_id": "qualified_leads",
                "value": None,
                "unit": "COUNT",
                "availability": "UNKNOWN",
                "dimension": "CHANNEL",
                "dimension_key": "facebook",
                "freshness": "UNKNOWN",
                "health_state": "UNKNOWN",
                "lineage_status": "MISMATCH",
                "source_refs": ["7-7:qualified"],
            },
        ]

    def read(self, filters=None):
        filters = filters or {}

        values = deepcopy(self.items)

        for key, expected in filters.items():
            values = [
                item
                for item in values
                if str(item.get(key)) == str(expected)
            ]

        values.sort(
            key=lambda item: (
                str(item.get("dimension") or ""),
                str(item.get("dimension_key") or ""),
                str(item.get("kpi_id") or ""),
                str(item.get("snapshot_id") or ""),
            )
        )

        return values

    def summary(self):
        return {
            "total_kpis": 3,
            "available_kpis": 2,
            "unknown_kpis": 1,
            "healthy_kpis": 1,
            "warning_kpis": 1,
            "unknown_health_kpis": 1,
            "fresh_kpis": 1,
            "stale_kpis": 1,
            "unknown_freshness_kpis": 1,
        }


def main():
    expected_routes = {
        ("GET", "/api/executive/kpis"),
        ("GET", "/api/executive/kpis/<kpi_id>"),
        ("GET", "/api/executive/kpis/summary"),
        ("GET", "/api/executive/kpis/dimensions"),
        ("GET", "/api/executive/kpis/health"),
        ("GET", "/api/executive/kpis/freshness"),
    }

    ok(
        "EI_8214_API_CONTRACT_PASS",
        KPI_API_VERSION == "EXECUTIVE_KPI_API/v1"
        and set(KPI_API_ROUTES) == expected_routes,
    )

    read_model = FakeReadModel()
    api = ExecutiveKPIAPI(read_model)

    # ---------------------------------------------------------
    # KPI list
    # ---------------------------------------------------------

    result = api.get_kpis()

    ok(
        "EI_8214_KPI_LIST_GET_PASS",
        result["ok"] is True
        and len(result["data"]) == 3,
    )

    # ---------------------------------------------------------
    # KPI detail
    # ---------------------------------------------------------

    result = api.get_kpi("revenue")

    ok(
        "EI_8214_KPI_DETAIL_GET_PASS",
        result["ok"] is True
        and result["data"]["kpi_id"] == "revenue",
    )

    # ---------------------------------------------------------
    # KPI not found
    # ---------------------------------------------------------

    result = api.get_kpi("not-found")

    ok(
        "EI_8214_KPI_NOT_FOUND_PASS",
        result["ok"] is False
        and result["error"]["code"] == "EXECUTIVE_KPI_NOT_FOUND",
    )

    # ---------------------------------------------------------
    # Summary
    # ---------------------------------------------------------

    result = api.get_summary()

    ok(
        "EI_8214_SUMMARY_GET_PASS",
        result["ok"] is True
        and result["data"]["total_kpis"] == 3,
    )

    # ---------------------------------------------------------
    # Dimensions
    # ---------------------------------------------------------

    result = api.get_dimensions()

    ok(
        "EI_8214_DIMENSIONS_GET_PASS",
        result["ok"] is True
        and "GLOBAL" in result["data"]
        and "CHANNEL" in result["data"],
    )

    # ---------------------------------------------------------
    # Health
    # ---------------------------------------------------------

    result = api.get_health()

    ok(
        "EI_8214_HEALTH_GET_PASS",
        result["ok"] is True
        and result["data"]["HEALTHY"] == 1
        and result["data"]["WARNING"] == 1
        and result["data"]["UNKNOWN"] == 1,
    )

    # ---------------------------------------------------------
    # Freshness
    # ---------------------------------------------------------

    result = api.get_freshness()

    ok(
        "EI_8214_FRESHNESS_GET_PASS",
        result["ok"] is True
        and result["data"]["FRESH"] == 1
        and result["data"]["STALE"] == 1
        and result["data"]["UNKNOWN"] == 1,
    )

    # ---------------------------------------------------------
    # Filter
    # ---------------------------------------------------------

    result = api.get_kpis(
        filters={
            "dimension": "CHANNEL",
            "dimension_key": "facebook",
        }
    )

    ok(
        "EI_8214_FILTER_PASS",
        result["ok"] is True
        and len(result["data"]) == 2
        and all(
            item["dimension"] == "CHANNEL"
            and item["dimension_key"] == "facebook"
            for item in result["data"]
        ),
    )

    # ---------------------------------------------------------
    # GET only
    # ---------------------------------------------------------

    ok(
        "EI_8214_GET_ONLY_PASS",
        all(
            method == "GET"
            for method, _ in KPI_API_ROUTES
        ),
    )

    ok(
        "EI_8214_NO_POST_PASS",
        all(
            method != "POST"
            for method, _ in KPI_API_ROUTES
        ),
    )

    ok(
        "EI_8214_NO_PUT_PASS",
        all(
            method != "PUT"
            for method, _ in KPI_API_ROUTES
        ),
    )

    ok(
        "EI_8214_NO_PATCH_PASS",
        all(
            method != "PATCH"
            for method, _ in KPI_API_ROUTES
        ),
    )

    ok(
        "EI_8214_NO_DELETE_PASS",
        all(
            method != "DELETE"
            for method, _ in KPI_API_ROUTES
        ),
    )

    paths = tuple(
        path.lower()
        for _, path in KPI_API_ROUTES
    )

    ok(
        "EI_8214_NO_EXECUTE_ENDPOINT_PASS",
        all("execute" not in path for path in paths),
    )

    ok(
        "EI_8214_NO_APPROVE_ENDPOINT_PASS",
        all("approve" not in path for path in paths),
    )

    ok(
        "EI_8214_NO_PUBLISH_ENDPOINT_PASS",
        all("publish" not in path for path in paths),
    )

    ok(
        "EI_8214_NO_ACTIVATE_ENDPOINT_PASS",
        all("activate" not in path for path in paths),
    )

    ok(
        "EI_8214_NO_BUDGET_CHANGE_ENDPOINT_PASS",
        all(
            "change-budget" not in path
            and "change_budget" not in path
            for path in paths
        ),
    )

    ok(
        "EI_8214_NO_PROVIDER_CHANGE_ENDPOINT_PASS",
        all(
            "change-provider" not in path
            and "change_provider" not in path
            for path in paths
        ),
    )

    ok(
        "EI_8214_NO_RECALCULATION_PASS",
        all(
            "recalculate" not in path
            for path in paths
        )
        and not hasattr(api, "recalculate")
        and not hasattr(api, "calculate"),
    )

    ok(
        "EI_8214_NO_HEALTH_REFRESH_PASS",
        all(
            "refresh-health" not in path
            and "refresh_health" not in path
            for path in paths
        )
        and not hasattr(api, "refresh_health"),
    )

    # ---------------------------------------------------------
    # Copy isolation
    # ---------------------------------------------------------

    result = api.get_kpis()
    result["data"][0]["kpi_id"] = "MUTATED"

    result_again = api.get_kpis()

    ok(
        "EI_8214_RESPONSE_COPY_ISOLATION_PASS",
        all(
            item["kpi_id"] != "MUTATED"
            for item in result_again["data"]
        )
        and all(
            item["kpi_id"] != "MUTATED"
            for item in read_model.items
        ),
    )

    # ---------------------------------------------------------
    # Determinism
    # ---------------------------------------------------------

    first = api.get_kpis()
    second = api.get_kpis()

    ok(
        "EI_8214_DETERMINISTIC_API_PASS",
        first == second,
    )

    # ---------------------------------------------------------
    # No Phase 7 write
    # ---------------------------------------------------------

    forbidden = (
        "post",
        "put",
        "patch",
        "delete",
        "write_phase7",
        "update_phase7",
        "save_phase7",
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
        "change_provider",
    )

    ok(
        "EI_8214_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(api, name)
            for name in forbidden
        ),
    )

    print("EI_8214_API_GATE_PASS = True")


if __name__ == "__main__":
    main()
