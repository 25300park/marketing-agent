import json,hashlib
from copy import deepcopy
from src.foundations.phase9_19_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase9_18_regression_pass","phase9_17_regression_pass","phase9_16_regression_pass","phase9_15_regression_pass","phase9_14_regression_pass","phase9_13_regression_pass","phase9_12_regression_pass","phase9_11_regression_pass","phase9_10_regression_pass","phase9_9_regression_pass","phase9_8_regression_pass","phase9_7_regression_pass","phase9_6_regression_pass","phase9_5_regression_pass","phase9_4_regression_pass","phase9_3_regression_pass","phase9_2_regression_pass","phase9_1_regression_pass","phase8_regression_pass","phase7_regression_pass","phase9_1_to_9_18_integration_pass","end_to_end_lineage_pass","authority_continuity_pass","human_control_boundary_pass","record_immutability_pass","state_consistency_pass","evidence_completeness_pass","audit_completeness_pass","cross_phase_consistency_pass","no_new_operational_authority_pass","no_auto_decision_pass","no_auto_authorization_pass","no_auto_execution_pass","no_auto_recovery_pass","no_auto_closure_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase9_19_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    state="BLOCKED" if any(v is False for v in vals) else "UNKNOWN" if any(v is None for v in vals) else "INCOMPLETE" if s.get("completion_evidence_present") is not True else "READY"
    r={"completion_state":state,"completion_ready":state=="READY","phase9_completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
