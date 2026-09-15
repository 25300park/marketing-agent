import json,hashlib
from copy import deepcopy
from src.foundations.phase10_6_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase10_5_regression_pass","phase10_4_regression_pass","phase10_3_regression_pass","phase10_2_regression_pass","phase10_1_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","phase10_1_contract_compatibility_pass","phase10_2_agent_registry_compatibility_pass","phase10_3_mapping_compatibility_pass","phase10_4_work_request_compatibility_pass","phase10_5_eligibility_compatibility_pass","eligible_decision_required_pass","authorization_recheck_required_pass","lineage_lock_required_pass","existing_agent_resolution_required_pass","existing_service_resolution_required_pass","dispatch_payload_integrity_required_pass","parameter_lock_required_pass","constraint_lock_required_pass","idempotency_required_pass","duplicate_dispatch_blocked_pass","execution_context_required_pass","existing_agent_invocation_only_pass","dispatch_timeout_boundary_pass","dispatch_failure_capture_required_pass","dispatch_receipt_immutability_pass","no_new_agent_engine_pass","no_new_queue_pass","no_duplicate_dispatch_engine_pass","no_arbitrary_agent_target_pass","no_arbitrary_service_target_pass","no_payload_override_pass","no_parameter_mutation_pass","no_constraint_mutation_pass","no_authorization_bypass_pass","no_eligibility_bypass_pass","no_auto_retry_pass","no_external_delivery_pass","no_budget_change_pass","no_provider_change_pass","no_secret_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase10_6_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    state="BLOCKED" if any(v is False for v in vals) else "UNKNOWN" if any(v is None for v in vals) else "INCOMPLETE" if s.get("completion_evidence_present") is not True else "READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
