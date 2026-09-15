import json,hashlib
from copy import deepcopy
from src.foundations.phase10_19_final_gate_contracts import TASK_COVERAGE
BASE_KEYS=("phase10_18_regression_pass","phase10_17_regression_pass","phase10_16_regression_pass","phase10_15_regression_pass","phase10_14_regression_pass","phase10_13_regression_pass","phase10_12_regression_pass","phase10_11_regression_pass","phase10_10_regression_pass","phase10_9_regression_pass","phase10_8_regression_pass","phase10_7_regression_pass","phase10_6_regression_pass","phase10_5_regression_pass","phase10_4_regression_pass","phase10_3_regression_pass","phase10_2_regression_pass","phase10_1_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","phase10_inventory_complete_pass","cross_phase_compatibility_required_pass","end_to_end_lineage_required_pass","state_consistency_required_pass","evidence_completeness_required_pass","audit_reference_integrity_required_pass","human_authority_boundary_required_pass","external_execution_boundary_required_pass","full_phase_regression_required_pass","no_new_operational_authority_pass","no_new_orchestrator_pass","no_new_workflow_engine_pass","no_new_queue_pass","no_new_approval_engine_pass","no_new_publish_engine_pass","no_new_recovery_engine_pass","no_agent_dispatch_pass","no_publish_authorization_pass","no_publish_execution_pass","no_external_delivery_pass","no_auto_retry_pass","no_auto_recovery_pass","no_auto_repair_pass","no_auto_republish_pass","no_state_mutation_pass","no_result_mutation_pass","no_execution_context_mutation_pass","no_lineage_mutation_pass","no_evidence_mutation_pass","no_audit_mutation_pass","no_provider_change_pass","no_model_change_pass","no_budget_change_pass","no_secret_mutation_pass","pii_secret_safety_pass","determinism_pass")
FINAL_COMPAT_KEYS=tuple(f"phase10_{i}_final_gate_compatibility_pass" for i in range(1,19))
REQUIRED_KEYS=BASE_KEYS+FINAL_COMPAT_KEYS
def evaluate_phase10_19_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    if any(v is False for v in vals): state="BLOCKED"
    elif any(v is None for v in vals): state="UNKNOWN"
    elif s.get("completion_evidence_present") is not True: state="INCOMPLETE"
    else: state="READY"
    r={"completion_state":state,"completion_ready":state=="READY","phase10_completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
