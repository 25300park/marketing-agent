import json,hashlib
from copy import deepcopy
from src.foundations.phase11_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase10_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","production_runtime_contract_ready_pass","production_runtime_config_ready_pass","production_environment_binding_ready_pass","existing_agent_service_binding_ready_pass","production_runtime_entrypoint_ready_pass","production_persistence_ready_pass","startup_state_reconciliation_ready_pass","production_dependencies_ready_pass","production_startup_ready_pass","production_shutdown_ready_pass","production_health_ready_pass","production_safety_ready_pass","production_environment_isolation_ready_pass","production_observability_ready_pass","production_failure_boundary_ready_pass","production_security_boundary_ready_pass","production_e2e_runtime_ready_pass","no_new_agent_pass","no_duplicate_runtime_engine_pass","no_duplicate_queue_pass","no_duplicate_approval_system_pass","no_authorization_bypass_pass","no_qa_bypass_pass","no_ceo_bypass_pass","no_publisher_bypass_pass","no_auto_external_publish_pass","no_auto_external_delivery_pass","no_provider_change_pass","no_model_change_pass","no_budget_change_pass","no_secret_persistence_pass","no_secret_mutation_pass","no_phase10_source_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase11_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    if any(v is False for v in vals): state="BLOCKED"
    elif any(v is None for v in vals): state="UNKNOWN"
    elif s.get("completion_evidence_present") is not True: state="INCOMPLETE"
    else: state="READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
