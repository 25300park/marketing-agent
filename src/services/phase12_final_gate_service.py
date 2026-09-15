import json,hashlib
from copy import deepcopy
from src.foundations.phase12_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase11_regression_pass","phase10_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","connector_registry_ready_pass","wordpress_connector_ready_pass","meta_connector_ready_pass","instagram_connector_ready_pass","youtube_connector_ready_pass","tiktok_boundary_ready_pass","credential_reference_binding_ready_pass","connector_health_ready_pass","payload_mapping_ready_pass","response_normalization_ready_pass","connector_error_classification_ready_pass","connector_idempotency_ready_pass","live_enablement_gate_ready_pass","dry_run_ready_pass","connector_e2e_readiness_pass","live_enablement_default_false_pass","no_live_external_publish_by_default_pass","no_auto_live_enablement_pass","no_credential_value_persistence_pass","no_secret_logging_pass","no_new_publisher_engine_pass","no_new_queue_pass","no_duplicate_delivery_engine_pass","no_qa_bypass_pass","no_ceo_bypass_pass","no_publisher_bypass_pass","no_human_authorization_bypass_pass","no_provider_change_pass","no_model_change_pass","no_budget_change_pass","no_phase11_source_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase12_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    if any(v is False for v in vals): state="BLOCKED"
    elif any(v is None for v in vals): state="UNKNOWN"
    elif s.get("completion_evidence_present") is not True: state="INCOMPLETE"
    else: state="READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
