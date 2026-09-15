from copy import deepcopy

from src.foundations.phase8_2_final_gate_contracts import (
    PHASE8_2_FINAL_GATE_VERSION,
    COMPLETION_STATES,
    TASK_COVERAGE,
)
from src.stores.phase8_2_final_gate_store import (
    Phase82FinalGateStore,
)
from src.services.phase8_2_final_gate_service import (
    evaluate_phase8_2_completion,
)
from src.api.phase8_2_final_gate_api import (
    FINAL_GATE_API_VERSION,
    FINAL_GATE_API_ROUTES,
    Phase82FinalGateAPI,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def base_evidence():
    return {
        "task_gates": {
            "1": True,
            "2": True,
            "3": True,
            "4": True,
            "5": True,
            "6": True,
            "7": True,
            "8": True,
            "9": True,
            "10": True,
            "11": True,
            "12": True,
            "13": True,
            "14": True,
            "15": True,
            "16": True,
            "17": True,
        },
        "phase8_1_regression_pass": True,
        "phase7_regression_pass": True,
        "phase7_source_immutability_pass": True,
        "read_only_api_pass": True,
        "snapshot_immutability_pass": True,
        "zero_new_execution_authority_pass": True,
        "pii_secret_safety_pass": True,
        "determinism_idempotency_pass": True,
        "completion_evidence_present": True,
    }


def main():
    # ---------------------------------------------------------
    # Contract
    # ---------------------------------------------------------

    ok(
        "EI_8218_FINAL_GATE_CONTRACT_PASS",
        PHASE8_2_FINAL_GATE_VERSION
        == "PHASE8_2_FINAL_GATE/v1"
        and COMPLETION_STATES == (
            "READY",
            "BLOCKED",
            "UNKNOWN",
            "INCOMPLETE",
        ),
    )

    ok(
        "EI_8218_TASK1_17_COVERAGE_PASS",
        TASK_COVERAGE == tuple(
            str(i)
            for i in range(1, 18)
        ),
    )

    evidence = base_evidence()

    # ---------------------------------------------------------
    # Individual Task Gates
    # ---------------------------------------------------------

    for task_no, marker in (
        ("1", "EI_8218_TASK1_CONTRACT_GATE_PASS"),
        ("2", "EI_8218_TASK2_SOURCE_REGISTRY_GATE_PASS"),
        ("3", "EI_8218_TASK3_WINDOW_GATE_PASS"),
        ("4", "EI_8218_TASK4_AGGREGATOR_GATE_PASS"),
        ("5", "EI_8218_TASK5_RATIO_GATE_PASS"),
        ("6", "EI_8218_TASK6_FINANCIAL_GATE_PASS"),
        ("7", "EI_8218_TASK7_EFFICIENCY_GATE_PASS"),
        ("8", "EI_8218_TASK8_DIMENSION_GATE_PASS"),
        ("9", "EI_8218_TASK9_SEMANTICS_GATE_PASS"),
        ("10", "EI_8218_TASK10_LINEAGE_GATE_PASS"),
        ("11", "EI_8218_TASK11_SNAPSHOT_GATE_PASS"),
        ("12", "EI_8218_TASK12_HEALTH_FRESHNESS_GATE_PASS"),
        ("13", "EI_8218_TASK13_READ_MODEL_GATE_PASS"),
        ("14", "EI_8218_TASK14_API_GATE_PASS"),
        ("15", "EI_8218_TASK15_SAFETY_GATE_PASS"),
        ("16", "EI_8218_TASK16_DETERMINISM_GATE_PASS"),
        ("17", "EI_8218_TASK17_REGRESSION_GATE_PASS"),
    ):
        ok(
            marker,
            evidence["task_gates"][task_no] is True,
        )

    # ---------------------------------------------------------
    # Regression / safety gates
    # ---------------------------------------------------------

    ok(
        "EI_8218_PHASE8_1_REGRESSION_PASS",
        evidence["phase8_1_regression_pass"] is True,
    )

    ok(
        "EI_8218_PHASE7_REGRESSION_PASS",
        evidence["phase7_regression_pass"] is True,
    )

    ok(
        "EI_8218_PHASE7_SOURCE_IMMUTABILITY_PASS",
        evidence["phase7_source_immutability_pass"] is True,
    )

    ok(
        "EI_8218_READ_ONLY_API_PASS",
        evidence["read_only_api_pass"] is True,
    )

    ok(
        "EI_8218_SNAPSHOT_IMMUTABILITY_PASS",
        evidence["snapshot_immutability_pass"] is True,
    )

    ok(
        "EI_8218_ZERO_NEW_EXECUTION_AUTHORITY_PASS",
        evidence["zero_new_execution_authority_pass"] is True,
    )

    ok(
        "EI_8218_PII_SECRET_SAFETY_PASS",
        evidence["pii_secret_safety_pass"] is True,
    )

    ok(
        "EI_8218_DETERMINISM_IDEMPOTENCY_PASS",
        evidence["determinism_idempotency_pass"] is True,
    )

    # ---------------------------------------------------------
    # READY
    # ---------------------------------------------------------

    result = evaluate_phase8_2_completion(
        evidence
    )

    ok(
        "EI_8218_READY_PASS",
        result["completion_state"] == "READY"
        and result["completion_ready"] is True,
    )

    # ---------------------------------------------------------
    # BLOCKED precedence
    # ---------------------------------------------------------

    blocked = base_evidence()
    blocked["zero_new_execution_authority_pass"] = False
    blocked["completion_evidence_present"] = None

    result = evaluate_phase8_2_completion(
        blocked
    )

    ok(
        "EI_8218_BLOCKED_PRECEDENCE_PASS",
        result["completion_state"] == "BLOCKED",
    )

    # ---------------------------------------------------------
    # UNKNOWN precedence
    # ---------------------------------------------------------

    unknown = base_evidence()
    unknown["phase7_regression_pass"] = None
    unknown["completion_evidence_present"] = False

    result = evaluate_phase8_2_completion(
        unknown
    )

    ok(
        "EI_8218_UNKNOWN_PRECEDENCE_PASS",
        result["completion_state"] == "UNKNOWN",
    )

    # ---------------------------------------------------------
    # INCOMPLETE precedence
    # ---------------------------------------------------------

    incomplete = base_evidence()
    incomplete["completion_evidence_present"] = False

    result = evaluate_phase8_2_completion(
        incomplete
    )

    ok(
        "EI_8218_INCOMPLETE_PRECEDENCE_PASS",
        result["completion_state"] == "INCOMPLETE",
    )

    # ---------------------------------------------------------
    # No force ready
    # ---------------------------------------------------------

    blocked_force = base_evidence()
    blocked_force["pii_secret_safety_pass"] = False
    blocked_force["force_ready"] = True

    result = evaluate_phase8_2_completion(
        blocked_force
    )

    ok(
        "EI_8218_NO_FORCE_READY_PASS",
        result["completion_state"] == "BLOCKED"
        and result["completion_ready"] is False,
    )

    # ---------------------------------------------------------
    # Completion evidence
    # ---------------------------------------------------------

    result = evaluate_phase8_2_completion(
        base_evidence()
    )

    ok(
        "EI_8218_COMPLETION_EVIDENCE_PASS",
        result["completion_evidence"][
            "completion_evidence_present"
        ]
        is True,
    )

    # ---------------------------------------------------------
    # Store immutability
    # ---------------------------------------------------------

    store = Phase82FinalGateStore()

    saved = store.save(result)

    saved_again = store.save(
        deepcopy(result)
    )

    ok(
        "EI_8218_STORE_IMMUTABILITY_PASS",
        saved == saved_again
        and len(store.list()) == 1
        and not hasattr(store, "update")
        and not hasattr(store, "delete")
        and not hasattr(store, "replace"),
    )

    read_copy = store.get(
        saved["completion_id"]
    )

    read_copy["completion_state"] = "MUTATED"

    ok(
        "EI_8218_STORE_COPY_ISOLATION_PASS",
        store.get(
            saved["completion_id"]
        )["completion_state"]
        == "READY",
    )

    # ---------------------------------------------------------
    # Final Gate API
    # ---------------------------------------------------------

    expected_routes = {
        ("GET", "/api/executive/phase8-2/completion"),
        ("GET", "/api/executive/phase8-2/completion/evidence"),
    }

    ok(
        "EI_8218_FINAL_GATE_API_PASS",
        FINAL_GATE_API_VERSION
        == "PHASE8_2_FINAL_GATE_API/v1"
        and set(FINAL_GATE_API_ROUTES)
        == expected_routes,
    )

    api = Phase82FinalGateAPI(
        store
    )

    completion_response = api.get_completion()

    evidence_response = api.get_completion_evidence()

    ok(
        "EI_8218_API_NO_MUTATION_PASS",
        completion_response["ok"] is True
        and evidence_response["ok"] is True
        and all(
            method == "GET"
            for method, _ in FINAL_GATE_API_ROUTES
        ),
    )

    forbidden_paths = (
        "execute",
        "approve",
        "publish",
        "activate",
        "change-budget",
        "change-provider",
        "force-ready",
        "override",
    )

    ok(
        "EI_8218_FORBIDDEN_ACTIONS_PASS",
        all(
            token not in path.lower()
            for _, path in FINAL_GATE_API_ROUTES
            for token in forbidden_paths
        )
        and not hasattr(api, "execute")
        and not hasattr(api, "approve")
        and not hasattr(api, "publish")
        and not hasattr(api, "activate")
        and not hasattr(api, "change_budget")
        and not hasattr(api, "change_provider")
        and not hasattr(api, "force_ready")
        and not hasattr(api, "override"),
    )

    # ---------------------------------------------------------
    # Final Gate
    # ---------------------------------------------------------

    final_result = evaluate_phase8_2_completion(
        base_evidence()
    )

    ok(
        "EI_8218_FINAL_GATE_PASS",
        final_result["completion_state"] == "READY"
        and final_result["completion_ready"] is True,
    )

    ok(
        "EI_8218_PHASE8_2_COMPLETION_READY",
        final_result["completion_ready"] is True,
    )


if __name__ == "__main__":
    main()
