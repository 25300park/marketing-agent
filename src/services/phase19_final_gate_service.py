import json,hashlib
from copy import deepcopy
from src.foundations.phase19_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase18_regression_pass","phase17_regression_pass","phase16_regression_pass","phase15_regression_pass","phase14_regression_pass","phase13_regression_pass","phase12_regression_pass","phase11_regression_pass","phase10_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","deployment_candidate_ready_pass","deployment_authorization_ready_pass","predeploy_environment_ready_pass","predeploy_backup_ready_pass","deployment_artifact_integrity_pass","controlled_deployment_request_ready_pass","deployment_execution_boundary_ready_pass","deployment_result_capture_ready_pass","startup_verification_pass","health_check_verification_pass","runtime_smoke_verification_pass","connector_dry_run_verification_pass","security_postdeploy_verification_pass","deployment_failure_boundary_ready_pass","rollback_boundary_ready_pass","deployment_closure_ready_pass","no_auto_deploy_pass","no_auto_release_pass","no_auto_live_enablement_pass","no_auto_external_publish_pass","no_auto_rollback_pass","no_auto_recovery_pass","no_auto_repair_pass","no_qa_bypass_pass","no_ceo_bypass_pass","no_publisher_bypass_pass","no_human_release_authorization_bypass_pass","no_human_rollback_authorization_bypass_pass","no_direct_secret_access_pass","no_secret_value_logging_pass","no_provider_change_pass","no_model_change_pass","no_budget_change_pass","no_new_deployment_engine_pass","no_new_runtime_engine_pass","no_new_queue_pass","no_new_approval_engine_pass","no_phase18_source_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase19_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    if any(v is False for v in vals): state="BLOCKED"
    elif any(v is None for v in vals): state="UNKNOWN"
    elif s.get("completion_evidence_present") is not True: state="INCOMPLETE"
    else: state="READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
