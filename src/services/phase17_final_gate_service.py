import json,hashlib
from copy import deepcopy
from src.foundations.phase17_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase16_regression_pass","phase15_regression_pass","phase14_regression_pass","phase13_regression_pass","phase12_regression_pass","phase11_regression_pass","phase10_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","happy_path_acceptance_pass","qa_reject_path_pass","ceo_reject_path_pass","publisher_block_path_pass","human_authorization_block_path_pass","credential_failure_path_pass","connector_failure_path_pass","provider_failure_path_pass","security_denial_path_pass","publish_verification_failure_path_pass","delivery_reconciliation_failure_path_pass","full_lineage_traceability_pass","audit_evidence_completeness_pass","console_traceability_pass","no_new_workflow_engine_pass","no_new_orchestrator_pass","no_new_queue_pass","no_new_approval_engine_pass","no_new_publish_engine_pass","no_direct_state_mutation_pass","no_direct_db_patch_pass","no_qa_bypass_pass","no_ceo_bypass_pass","no_publisher_bypass_pass","no_human_authorization_bypass_pass","no_auto_live_enablement_pass","no_auto_external_publish_pass","no_auto_retry_pass","no_auto_recovery_pass","no_auto_repair_pass","no_secret_value_storage_pass","no_secret_value_logging_pass","no_provider_change_pass","no_model_change_pass","no_budget_change_pass","no_phase16_source_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase17_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    if any(v is False for v in vals): state="BLOCKED"
    elif any(v is None for v in vals): state="UNKNOWN"
    elif s.get("completion_evidence_present") is not True: state="INCOMPLETE"
    else: state="READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
