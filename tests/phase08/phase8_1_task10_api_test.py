from copy import deepcopy

from src.api.executive_intelligence_api import (
    EXECUTIVE_API_VERSION,
    EXECUTIVE_API_ROUTES,
    ExecutiveIntelligenceAPI,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


class FakeExecutiveReadModel:
    def __init__(self):
        self.metrics = [
            {
                "metric_id": "revenue",
                "metric_name": "Revenue",
            }
        ]

        self.snapshots = [
            {
                "snapshot_id": "snapshot-001",
                "metric_id": "revenue",
                "value": 125000.0,
            }
        ]

        self.health = {
            "health": "HEALTHY",
        }

        self.evidence = {
            "evidence-001": {
                "evidence_id": "evidence-001",
                "source_phase": "7-1",
            }
        }

        self.readiness = {
            "readiness": "READY",
            "reason": "READY_WITH_VALID_EXECUTIVE_DATA",
        }

    def read_metrics(self):
        return deepcopy(self.metrics)

    def read_snapshots(self):
        return deepcopy(self.snapshots)

    def read_health(self):
        return deepcopy(self.health)

    def read_evidence(self, evidence_id):
        value = self.evidence.get(evidence_id)
        return deepcopy(value) if value is not None else None

    def read_readiness(self):
        return deepcopy(self.readiness)


def main():
    expected_routes = {
        ("GET", "/api/executive/metrics"),
        ("GET", "/api/executive/kpi-snapshots"),
        ("GET", "/api/executive/health"),
        ("GET", "/api/executive/evidence/<id>"),
        ("GET", "/api/executive/readiness"),
    }

    ok(
        "EI_810_API_CONTRACT_PASS",
        EXECUTIVE_API_VERSION == "EXECUTIVE_INTELLIGENCE_API/v1"
        and set(EXECUTIVE_API_ROUTES) == expected_routes,
    )

    read_model = FakeExecutiveReadModel()
    api = ExecutiveIntelligenceAPI(read_model)

    # ---------------------------------------------------------
    # Metrics
    # ---------------------------------------------------------

    result = api.get_metrics()

    ok(
        "EI_810_METRICS_GET_PASS",
        result["ok"] is True
        and result["data"][0]["metric_id"] == "revenue",
    )

    # ---------------------------------------------------------
    # KPI snapshots
    # ---------------------------------------------------------

    result = api.get_kpi_snapshots()

    ok(
        "EI_810_KPI_SNAPSHOTS_GET_PASS",
        result["ok"] is True
        and result["data"][0]["snapshot_id"] == "snapshot-001",
    )

    # ---------------------------------------------------------
    # Health
    # ---------------------------------------------------------

    result = api.get_health()

    ok(
        "EI_810_HEALTH_GET_PASS",
        result["ok"] is True
        and result["data"]["health"] == "HEALTHY",
    )

    # ---------------------------------------------------------
    # Evidence
    # ---------------------------------------------------------

    result = api.get_evidence("evidence-001")

    ok(
        "EI_810_EVIDENCE_GET_PASS",
        result["ok"] is True
        and result["data"]["evidence_id"] == "evidence-001",
    )

    # ---------------------------------------------------------
    # Readiness
    # ---------------------------------------------------------

    result = api.get_readiness()

    ok(
        "EI_810_READINESS_GET_PASS",
        result["ok"] is True
        and result["data"]["readiness"] == "READY",
    )

    # ---------------------------------------------------------
    # Evidence missing
    # ---------------------------------------------------------

    result = api.get_evidence("missing-evidence")

    ok(
        "EI_810_EVIDENCE_NOT_FOUND_PASS",
        result["ok"] is False
        and result["error"]["code"] == "EXECUTIVE_EVIDENCE_NOT_FOUND",
    )

    # ---------------------------------------------------------
    # GET only
    # ---------------------------------------------------------

    ok(
        "EI_810_READ_ONLY_METHODS_PASS",
        all(method == "GET" for method, _ in EXECUTIVE_API_ROUTES),
    )

    ok(
        "EI_810_NO_POST_PASS",
        all(method != "POST" for method, _ in EXECUTIVE_API_ROUTES),
    )

    ok(
        "EI_810_NO_PUT_PASS",
        all(method != "PUT" for method, _ in EXECUTIVE_API_ROUTES),
    )

    ok(
        "EI_810_NO_PATCH_PASS",
        all(method != "PATCH" for method, _ in EXECUTIVE_API_ROUTES),
    )

    ok(
        "EI_810_NO_DELETE_PASS",
        all(method != "DELETE" for method, _ in EXECUTIVE_API_ROUTES),
    )

    paths = tuple(path.lower() for _, path in EXECUTIVE_API_ROUTES)

    ok(
        "EI_810_NO_EXECUTE_ENDPOINT_PASS",
        all("execute" not in path for path in paths),
    )

    ok(
        "EI_810_NO_APPROVE_ENDPOINT_PASS",
        all("approve" not in path for path in paths),
    )

    ok(
        "EI_810_NO_PUBLISH_ENDPOINT_PASS",
        all("publish" not in path for path in paths),
    )

    ok(
        "EI_810_NO_ACTIVATE_ENDPOINT_PASS",
        all("activate" not in path for path in paths),
    )

    ok(
        "EI_810_NO_BUDGET_CHANGE_ENDPOINT_PASS",
        all(
            "change-budget" not in path
            and "change_budget" not in path
            for path in paths
        ),
    )

    ok(
        "EI_810_NO_PROVIDER_CHANGE_ENDPOINT_PASS",
        all(
            "change-provider" not in path
            and "change_provider" not in path
            for path in paths
        ),
    )

    # ---------------------------------------------------------
    # No Phase 7 write
    # ---------------------------------------------------------

    forbidden_api_methods = (
        "post",
        "put",
        "patch",
        "delete",
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
        "change_provider",
        "override_authority",
        "save",
        "append",
        "upsert",
        "replace",
    )

    ok(
        "EI_810_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(api, name)
            for name in forbidden_api_methods
        ),
    )

    # ---------------------------------------------------------
    # No authority mutation
    # ---------------------------------------------------------

    ok(
        "EI_810_NO_AUTHORITY_MUTATION_PASS",
        not hasattr(api, "set_authority")
        and not hasattr(api, "grant_authority")
        and not hasattr(api, "override_authority"),
    )

    # ---------------------------------------------------------
    # Copy isolation
    # ---------------------------------------------------------

    result = api.get_metrics()
    result["data"][0]["metric_name"] = "MUTATED"

    result_again = api.get_metrics()

    ok(
        "EI_810_RESPONSE_COPY_ISOLATION_PASS",
        result_again["data"][0]["metric_name"] == "Revenue"
        and read_model.metrics[0]["metric_name"] == "Revenue",
    )

    # ---------------------------------------------------------
    # Deterministic read
    # ---------------------------------------------------------

    first = api.get_readiness()
    second = api.get_readiness()

    ok(
        "EI_810_DETERMINISTIC_READ_PASS",
        first == second,
    )

    print("EI_810_API_GATE_PASS = True")


if __name__ == "__main__":
    main()
