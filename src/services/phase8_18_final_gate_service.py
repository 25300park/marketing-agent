import hashlib,json
from copy import deepcopy
from src.foundations.phase8_18_final_gate_contracts import TASK_COVERAGE

def evaluate_phase8_18_completion(evidence):
    s=deepcopy(evidence or {})
    tg=s.get("task_gates") or {}
    vals=[tg.get(t) for t in TASK_COVERAGE]
    keys=("phase8_17_regression_pass","phase8_16_regression_pass","phase8_15_regression_pass","phase8_14_regression_pass","phase8_13_regression_pass","phase8_12_regression_pass","phase8_11_regression_pass","phase8_10_regression_pass","phase8_9_regression_pass","phase8_8_regression_pass","phase8_7_regression_pass","phase8_6_regression_pass","phase8_5_regression_pass","phase8_4_regression_pass","phase8_3_regression_pass","phase8_2_regression_pass","phase8_1_regression_pass","phase7_regression_pass","source_immutability_pass","read_only_api_pass","snapshot_immutability_pass","zero_new_execution_authority_pass","pii_secret_safety_pass","determinism_idempotency_pass","human_decision_boundary_pass","outcome_accountability_pass","learning_governance_feedback_pass","policy_change_control_pass","manual_adoption_control_pass","policy_outcome_verification_pass","policy_archive_governance_pass","governance_knowledge_retrieval_pass","strategic_advisory_synthesis_pass","advisory_validation_decision_preparation_pass","human_decision_recording_governance_trace_pass","decision_outcome_monitoring_followup_governance_pass","decision_review_corrective_action_preparation_pass")
    vals += [s.get(k) for k in keys]
    state="BLOCKED" if any(v is False for v in vals) else "UNKNOWN" if any(v is None for v in vals) else "INCOMPLETE" if s.get("completion_evidence_present") is not True else "READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
