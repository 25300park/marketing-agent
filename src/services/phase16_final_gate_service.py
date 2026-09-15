import json,hashlib
from copy import deepcopy
from src.foundations.phase16_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase15_regression_pass","phase14_regression_pass","phase13_regression_pass","phase12_regression_pass","phase11_regression_pass","phase10_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","executive_overview_ready_pass","agent_status_console_ready_pass","campaign_operations_console_ready_pass","qa_console_ready_pass","ceo_approval_console_ready_pass","publisher_console_ready_pass","runtime_operations_console_ready_pass","connector_delivery_console_ready_pass","incident_attention_console_ready_pass","system_health_console_ready_pass","audit_evidence_console_ready_pass","security_access_console_ready_pass","console_rbac_ready_pass","console_action_boundary_ready_pass","console_e2e_readiness_pass","accessibility_ready_pass","no_new_business_state_pass","no_new_workflow_engine_pass","no_new_queue_pass","no_new_approval_engine_pass","no_new_security_engine_pass","no_direct_db_mutation_pass","no_direct_state_mutation_pass","no_qa_bypass_pass","no_ceo_bypass_pass","no_publisher_bypass_pass","no_human_authorization_bypass_pass","no_direct_external_publish_pass","no_direct_recovery_execution_pass","no_secret_value_display_pass","no_secret_value_api_response_pass","no_secret_value_logging_pass","no_role_self_elevation_pass","no_admin_implicit_authority_pass","no_provider_change_pass","no_model_change_pass","no_budget_change_pass","no_phase15_source_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase16_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    if any(v is False for v in vals): state="BLOCKED"
    elif any(v is None for v in vals): state="UNKNOWN"
    elif s.get("completion_evidence_present") is not True: state="INCOMPLETE"
    else: state="READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
