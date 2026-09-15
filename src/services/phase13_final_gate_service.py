import json,hashlib
from copy import deepcopy
from src.foundations.phase13_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase12_regression_pass","phase11_regression_pass","phase10_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","secret_reference_registry_ready_pass","environment_binding_ready_pass","connector_credential_mapping_ready_pass","provider_credential_mapping_ready_pass","database_credential_boundary_ready_pass","credential_resolver_ready_pass","credential_availability_validation_ready_pass","credential_scope_validation_ready_pass","expiry_rotation_metadata_ready_pass","environment_separation_ready_pass","secret_startup_gate_ready_pass","secret_redaction_ready_pass","audit_secret_safety_ready_pass","credential_failure_boundary_ready_pass","secret_mutation_boundary_ready_pass","secret_e2e_readiness_pass","no_plaintext_secret_persistence_pass","no_secret_value_logging_pass","no_secret_value_audit_storage_pass","no_secret_creation_pass","no_secret_mutation_pass","no_auto_secret_rotation_pass","no_cross_environment_secret_use_pass","no_cross_scope_credential_use_pass","no_dev_secret_in_production_pass","no_production_secret_in_test_pass","no_credential_export_pass","no_qa_bypass_pass","no_ceo_bypass_pass","no_publisher_bypass_pass","no_human_authorization_bypass_pass","no_provider_change_pass","no_model_change_pass","no_budget_change_pass","no_new_secret_engine_pass","no_new_connector_engine_pass","no_new_queue_pass","no_phase12_source_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase13_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    if any(v is False for v in vals): state="BLOCKED"
    elif any(v is None for v in vals): state="UNKNOWN"
    elif s.get("completion_evidence_present") is not True: state="INCOMPLETE"
    else: state="READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
