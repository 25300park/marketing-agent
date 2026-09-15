import json,hashlib
from copy import deepcopy
from src.foundations.phase18_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase17_regression_pass","phase16_regression_pass","phase15_regression_pass","phase14_regression_pass","phase13_regression_pass","phase12_regression_pass","phase11_regression_pass","phase10_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","release_candidate_manifest_ready_pass","build_identity_ready_pass","environment_readiness_pass","configuration_readiness_pass","database_readiness_pass","credential_readiness_pass","connector_readiness_pass","security_readiness_pass","runtime_readiness_pass","monitoring_readiness_pass","console_readiness_pass","backup_readiness_pass","rollback_readiness_pass","release_risk_acceptable_pass","deployment_preconditions_ready_pass","human_release_authorization_boundary_ready_pass","full_release_readiness_pass","no_auto_deploy_pass","no_auto_release_pass","no_auto_database_migration_pass","no_auto_schema_repair_pass","no_auto_live_enablement_pass","no_auto_external_publish_pass","no_auto_rollback_pass","no_auto_recovery_pass","no_auto_repair_pass","no_qa_bypass_pass","no_ceo_bypass_pass","no_publisher_bypass_pass","no_human_release_authorization_bypass_pass","no_secret_value_in_release_manifest_pass","no_secret_value_logging_pass","no_provider_change_pass","no_model_change_pass","no_budget_change_pass","no_new_deployment_engine_pass","no_new_workflow_engine_pass","no_new_queue_pass","no_phase17_source_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase18_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    if any(v is False for v in vals): state="BLOCKED"
    elif any(v is None for v in vals): state="UNKNOWN"
    elif s.get("completion_evidence_present") is not True: state="INCOMPLETE"
    else: state="READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
