import json,hashlib
from copy import deepcopy
from src.foundations.phase10_5_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase10_4_regression_pass","phase10_3_regression_pass","phase10_2_regression_pass","phase10_1_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","phase10_1_contract_compatibility_pass","phase10_2_agent_registry_compatibility_pass","phase10_3_mapping_compatibility_pass","phase10_4_work_request_compatibility_pass","ready_work_request_required_pass","authorization_freshness_required_pass","work_type_allowlist_recheck_required_pass","existing_agent_recheck_required_pass","agent_availability_required_pass","agent_work_type_compatibility_required_pass","parameter_integrity_required_pass","constraint_integrity_required_pass","precondition_recheck_required_pass","dependency_readiness_required_pass","evidence_completeness_required_pass","gate_readiness_required_pass","idempotency_required_pass","duplicate_dispatch_blocked_pass","eligibility_record_immutability_pass","no_runtime_dispatch_pass","no_direct_agent_execution_pass","no_authorization_creation_pass","no_authorization_mutation_pass","no_work_request_mutation_pass","no_task_mapping_mutation_pass","no_agent_mutation_pass","no_gate_approval_pass","no_gate_bypass_pass","no_new_agent_pass","no_new_work_type_pass","no_new_queue_pass","no_auto_retry_pass","no_external_delivery_pass","no_budget_change_pass","no_provider_change_pass","no_secret_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase10_5_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    state="BLOCKED" if any(v is False for v in vals) else "UNKNOWN" if any(v is None for v in vals) else "INCOMPLETE" if s.get("completion_evidence_present") is not True else "READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
