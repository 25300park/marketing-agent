import json,hashlib
from copy import deepcopy
from src.foundations.phase9_17_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase9_16_regression_pass","phase9_15_regression_pass","phase9_14_regression_pass","phase9_13_regression_pass","phase9_12_regression_pass","phase9_11_regression_pass","phase9_10_regression_pass","phase9_9_regression_pass","phase9_8_regression_pass","phase9_7_regression_pass","phase9_6_regression_pass","phase9_5_regression_pass","phase9_4_regression_pass","phase9_3_regression_pass","phase9_2_regression_pass","phase9_1_regression_pass","phase8_regression_pass","source_immutability_pass","recovery_governance_record_immutability_pass","recovery_authorization_immutability_pass","recovery_preparation_immutability_pass","authorized_recovery_required_pass","authorization_not_expired_pass","authorization_not_superseded_pass","recovery_type_allowlist_required_pass","target_lock_required_pass","parameter_integrity_required_pass","recovery_precondition_recheck_required_pass","recovery_dependency_recheck_required_pass","recovery_idempotency_required_pass","duplicate_recovery_blocked_pass","recovery_result_verification_required_pass","recovery_result_immutable_pass","no_authorization_bypass_pass","no_arbitrary_recovery_pass","no_retry_loop_pass","no_rollback_loop_pass","no_auto_second_recovery_pass","no_auto_corrective_action_pass","no_external_publish_pass","no_external_delivery_pass","no_budget_change_pass","no_policy_change_pass","no_provider_change_pass","no_secret_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase9_17_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    state="BLOCKED" if any(v is False for v in vals) else "UNKNOWN" if any(v is None for v in vals) else "INCOMPLETE" if s.get("completion_evidence_present") is not True else "READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
