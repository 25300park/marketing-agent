import json,hashlib
from copy import deepcopy
from src.foundations.phase9_16_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase9_15_regression_pass","phase9_14_regression_pass","phase9_13_regression_pass","phase9_12_regression_pass","phase9_11_regression_pass","phase9_10_regression_pass","phase9_9_regression_pass","phase9_8_regression_pass","phase9_7_regression_pass","phase9_6_regression_pass","phase9_5_regression_pass","phase9_4_regression_pass","phase9_3_regression_pass","phase9_2_regression_pass","phase9_1_regression_pass","phase8_regression_pass","source_immutability_pass","execution_result_immutability_pass","verification_record_immutability_pass","recovery_governance_record_immutability_pass","human_recovery_authorization_required_pass","authorized_role_required_pass","recovery_evidence_required_pass","recovery_path_selection_required_pass","target_lock_required_pass","parameter_lock_required_pass","recovery_precondition_required_pass","recovery_dependency_required_pass","risk_acknowledgement_required_pass","idempotency_required_for_retry_pass","recovery_authorization_immutability_pass","recovery_preparation_immutability_pass","no_auto_recovery_authorization_pass","no_auto_retry_pass","no_auto_rollback_pass","no_recovery_execution_pass","no_external_publish_pass","no_external_delivery_pass","no_budget_change_pass","no_policy_change_pass","no_provider_change_pass","no_secret_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase9_16_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    state="BLOCKED" if any(v is False for v in vals) else "UNKNOWN" if any(v is None for v in vals) else "INCOMPLETE" if s.get("completion_evidence_present") is not True else "READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
