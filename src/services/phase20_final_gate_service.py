import json,hashlib
from copy import deepcopy
from src.foundations.phase20_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase19_regression_pass","phase18_regression_pass","phase17_regression_pass","phase16_regression_pass","phase15_regression_pass","phase14_regression_pass","phase13_regression_pass","phase12_regression_pass","phase11_regression_pass","phase10_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","production_baseline_ready_pass","deployed_build_identity_locked_pass","production_configuration_baseline_ready_pass","runtime_stability_pass","database_stability_pass","provider_connector_stability_pass","security_stability_pass","secret_credential_stability_pass","monitoring_incident_stability_pass","console_operational_readiness_pass","business_workflow_acceptance_pass","publish_delivery_safety_acceptance_pass","backup_restore_rollback_assurance_pass","operational_runbook_ready_pass","go_live_risk_acceptable_pass","human_go_live_authorization_boundary_ready_pass","full_system_regression_pass","no_auto_go_live_pass","no_auto_live_enablement_pass","no_auto_external_publish_pass","no_auto_deploy_pass","no_auto_rollback_pass","no_auto_recovery_pass","no_auto_repair_pass","no_qa_bypass_pass","no_ceo_bypass_pass","no_publisher_bypass_pass","no_human_authorization_bypass_pass","no_human_go_live_authorization_bypass_pass","no_role_self_elevation_pass","no_privilege_escalation_pass","no_secret_value_storage_pass","no_secret_value_logging_pass","no_direct_secret_access_pass","no_provider_change_pass","no_model_change_pass","no_budget_change_pass","no_new_workflow_engine_pass","no_new_orchestrator_pass","no_new_queue_pass","no_new_approval_engine_pass","no_new_publish_engine_pass","no_phase19_source_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase20_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    if any(v is False for v in vals): state="BLOCKED"
    elif any(v is None for v in vals): state="UNKNOWN"
    elif s.get("completion_evidence_present") is not True: state="INCOMPLETE"
    else: state="READY"
    r={"completion_state":state,"completion_ready":state=="READY","production_go_live_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
