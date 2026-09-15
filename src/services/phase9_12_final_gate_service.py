import hashlib,json
from copy import deepcopy
from src.foundations.phase9_12_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase9_11_regression_pass","phase9_10_regression_pass","phase9_9_regression_pass","phase9_8_regression_pass","phase9_7_regression_pass","phase9_6_regression_pass","phase9_5_regression_pass","phase9_4_regression_pass","phase9_3_regression_pass","phase9_2_regression_pass","phase9_1_regression_pass","phase8_regression_pass","source_immutability_pass","original_decision_immutability_pass","corrective_decision_immutability_pass","preparation_packet_immutability_pass","ready_preparation_required_pass","human_authorization_origin_required_pass","authorized_role_required_pass","authorization_evidence_required_pass","target_confirmation_required_pass","parameter_confirmation_required_pass","constraint_confirmation_required_pass","dependency_confirmation_required_pass","precondition_confirmation_required_pass","impact_acknowledgement_required_pass","rollback_confirmation_required_pass","no_auto_authorization_pass","no_auto_execution_pass","no_execution_performed_pass","no_campaign_mutation_pass","no_budget_change_pass","no_policy_change_pass","no_publish_pass","no_provider_change_pass","authorization_record_immutability_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase9_12_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    state="BLOCKED" if any(v is False for v in vals) else "UNKNOWN" if any(v is None for v in vals) else "INCOMPLETE" if s.get("completion_evidence_present") is not True else "READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
