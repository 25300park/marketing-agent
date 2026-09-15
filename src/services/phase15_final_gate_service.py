import json,hashlib
from copy import deepcopy
from src.foundations.phase15_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase14_regression_pass","phase13_regression_pass","phase12_regression_pass","phase11_regression_pass","phase10_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","runtime_health_monitoring_ready_pass","agent_health_monitoring_ready_pass","provider_health_monitoring_ready_pass","connector_health_monitoring_ready_pass","persistence_health_monitoring_ready_pass","pending_work_visibility_ready_pass","failure_event_intake_ready_pass","incident_classification_ready_pass","incident_severity_ready_pass","incident_correlation_ready_pass","manual_recovery_eligibility_ready_pass","recovery_preparation_ready_pass","recovery_authorization_boundary_ready_pass","operational_alert_ready_pass","incident_audit_ready_pass","operations_e2e_readiness_pass","no_auto_retry_pass","no_auto_recovery_pass","no_auto_repair_pass","no_auto_restart_pass","no_auto_provider_switch_pass","no_auto_model_switch_pass","no_auto_connector_switch_pass","no_automatic_incident_closure_pass","no_automatic_security_override_pass","no_qa_bypass_pass","no_ceo_bypass_pass","no_publisher_bypass_pass","no_human_authorization_bypass_pass","no_secret_mutation_pass","no_secret_value_logging_pass","no_new_execution_engine_pass","no_new_queue_pass","no_new_approval_engine_pass","no_new_recovery_engine_pass","no_phase14_source_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase15_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    if any(v is False for v in vals): state="BLOCKED"
    elif any(v is None for v in vals): state="UNKNOWN"
    elif s.get("completion_evidence_present") is not True: state="INCOMPLETE"
    else: state="READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
