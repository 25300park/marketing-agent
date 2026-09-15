from copy import deepcopy

from src.foundations.phase8_1_final_gate_contracts import (
    FINAL_GATE_VERSION,
    FINAL_GATE_STATES,
    REQUIRED_TASKS,
    FORBIDDEN_ACTIONS,
)
from phase8_1_final_gate_store import Phase8FinalGateStore
from phase8_1_final_gate_service import Phase8FinalGateService
from src.api.phase8_1_final_gate_api import Phase8FinalGateAPI


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def main():
    # ---------------------------------------------------------
    # Contract
    # ---------------------------------------------------------

    ok(
        "EI_814_FINAL_GATE_CONTRACT_PASS",
        FINAL_GATE_VERSION == "PHASE8_1_EXECUTIVE_INTELLIGENCE_FINAL_GATE/v1"
        and FINAL_GATE_STATES == (
            "READY",
            "BLOCKED",
            "STALE",
            "UNKNOWN",
            "INCOMPLETE",
        ),
    )

    ok(
        "EI_814_TASK1_13_COVERAGE_PASS",
        REQUIRED_TASKS == tuple(range(1, 14)),
    )

    store = Phase8FinalGateStore()
    service = Phase8FinalGateService(store)

    evidence = service.default_evidence()

    # ---------------------------------------------------------
    # Phase 7 regression
    # ---------------------------------------------------------

    ok(
        "EI_814_PHASE7_REGRESSION_PASS",
        evidence["phase7_regression"] is True,
    )

    ok(
        "EI_814_PHASE7_SOURCE_IMMUTABILITY_PASS",
        evidence["phase7_source_immutable"] is True,
    )

    # ---------------------------------------------------------
    # Task gates
    # ---------------------------------------------------------

    ok(
        "EI_814_LINEAGE_GATE_PASS",
        evidence["task_results"][4] is True,
    )

    ok(
        "EI_814_SNAPSHOT_GATE_PASS",
        evidence["task_results"][5] is True,
    )

    ok(
        "EI_814_FRESHNESS_GATE_PASS",
        evidence["task_results"][6] is True,
    )

    ok(
        "EI_814_HEALTH_GATE_PASS",
        evidence["task_results"][7] is True,
    )

    ok(
        "EI_814_READINESS_GATE_PASS",
        evidence["task_results"][8] is True,
    )

    ok(
        "EI_814_AUTHORITY_GATE_PASS",
        evidence["task_results"][9] is True,
    )

    ok(
        "EI_814_API_READ_ONLY_PASS",
        evidence["task_results"][10] is True
        and evidence["api_read_only"] is True,
    )

    ok(
        "EI_814_DATA_SAFETY_GATE_PASS",
        evidence["task_results"][11] is True,
    )

    ok(
        "EI_814_DETERMINISM_GATE_PASS",
        evidence["task_results"][12] is True,
    )

    # ---------------------------------------------------------
    # READY
    # ---------------------------------------------------------

    result = service.evaluate(evidence)

    ok(
        "EI_814_READY_PASS",
        result["decision"] == "READY",
    )

    # ---------------------------------------------------------
    # BLOCKED precedence
    # ---------------------------------------------------------

    blocked = deepcopy(evidence)
    blocked["authority_safe"] = False
    blocked["freshness_state"] = "EXPIRED"

    result = service.evaluate(blocked)

    ok(
        "EI_814_BLOCKED_PRECEDENCE_PASS",
        result["decision"] == "BLOCKED",
    )

    # ---------------------------------------------------------
    # STALE precedence
    # ---------------------------------------------------------

    stale = deepcopy(evidence)
    stale["freshness_state"] = "EXPIRED"
    stale["lineage_state"] = "UNKNOWN"

    result = service.evaluate(stale)

    ok(
        "EI_814_STALE_PRECEDENCE_PASS",
        result["decision"] == "STALE",
    )

    # ---------------------------------------------------------
    # UNKNOWN precedence
    # ---------------------------------------------------------

    unknown = deepcopy(evidence)
    unknown["lineage_state"] = "UNKNOWN"

    result = service.evaluate(unknown)

    ok(
        "EI_814_UNKNOWN_PRECEDENCE_PASS",
        result["decision"] == "UNKNOWN",
    )

    # ---------------------------------------------------------
    # INCOMPLETE
    # ---------------------------------------------------------

    incomplete = deepcopy(evidence)
    incomplete["task_results"][13] = False

    result = service.evaluate(incomplete)

    ok(
        "EI_814_INCOMPLETE_PRECEDENCE_PASS",
        result["decision"] == "INCOMPLETE",
    )

    # ---------------------------------------------------------
    # No force READY
    # ---------------------------------------------------------

    ok(
        "EI_814_NO_FORCE_READY_PASS",
        not hasattr(service, "force_ready")
        and not hasattr(service, "override_ready")
        and not hasattr(service, "force_pass"),
    )

    # ---------------------------------------------------------
    # No execution authority
    # ---------------------------------------------------------

    forbidden_methods = (
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
        "change_provider",
        "override_ceo_authority",
    )

    ok(
        "EI_814_ZERO_NEW_EXECUTION_AUTHORITY_PASS",
        all(
            not hasattr(service, name)
            for name in forbidden_methods
        ),
    )

    # ---------------------------------------------------------
    # Completion evidence
    # ---------------------------------------------------------

    completion = service.completion_evidence(evidence)

    ok(
        "EI_814_COMPLETION_EVIDENCE_PASS",
        completion["completion_ready"] is True
        and completion["decision"] == "READY"
        and completion["task_count"] == 13,
    )

    # ---------------------------------------------------------
    # Store immutability
    # ---------------------------------------------------------

    saved = store.save(result)
    saved["decision"] = "MUTATED"

    stored_again = store.get(result["final_gate_id"])

    ok(
        "EI_814_STORE_IMMUTABILITY_PASS",
        stored_again["decision"] != "MUTATED",
    )

    # ---------------------------------------------------------
    # Read-only API
    # ---------------------------------------------------------

    api = Phase8FinalGateAPI(service)

    api_result = api.get_final_gate()

    ok(
        "EI_814_FINAL_GATE_API_PASS",
        api_result["ok"] is True
        and api_result["data"]["decision"] == "READY",
    )

    forbidden_api = (
        "post",
        "put",
        "patch",
        "delete",
        "execute",
        "approve",
        "publish",
        "activate",
        "force_ready",
        "override_ready",
    )

    ok(
        "EI_814_API_NO_MUTATION_PASS",
        all(
            not hasattr(api, name)
            for name in forbidden_api
        ),
    )

    # ---------------------------------------------------------
    # Forbidden action contract
    # ---------------------------------------------------------

    ok(
        "EI_814_FORBIDDEN_ACTIONS_PASS",
        set(FORBIDDEN_ACTIONS) >= {
            "EXECUTE_OPTIMIZATION",
            "APPROVE_EXECUTION",
            "ACTIVATE_PRODUCTION",
            "PUBLISH_CONTENT",
            "CHANGE_BUDGET",
            "CHANGE_PROVIDER",
            "OVERRIDE_CEO_AUTHORITY",
        },
    )

    # ---------------------------------------------------------
    # Final gate
    # ---------------------------------------------------------

    final_result = service.evaluate(
        service.default_evidence()
    )

    ok(
        "EI_814_FINAL_GATE_PASS",
        final_result["decision"] == "READY",
    )

    print("EI_814_PHASE8_1_COMPLETION_READY = True")


if __name__ == "__main__":
    main()
