import json,hashlib
from copy import deepcopy
from src.foundations.phase10_4_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase10_3_regression_pass","phase10_2_regression_pass","phase10_1_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","phase10_1_contract_compatibility_pass","phase10_2_agent_registry_compatibility_pass","phase10_3_mapping_compatibility_pass","valid_task_mapping_required_pass","authorization_lineage_required_pass","work_type_binding_required_pass","existing_agent_binding_required_pass","service_binding_required_pass","parameter_snapshot_required_pass","constraint_snapshot_required_pass","precondition_snapshot_required_pass","evidence_snapshot_required_pass","gate_binding_required_pass","dependency_binding_required_pass","idempotency_required_pass","duplicate_work_request_blocked_pass","work_request_immutability_pass","no_runtime_dispatch_pass","no_direct_agent_execution_pass","no_authorization_creation_pass","no_authorization_mutation_pass","no_mapping_mutation_pass","no_agent_mutation_pass","no_gate_approval_pass","no_gate_bypass_pass","no_new_agent_pass","no_new_work_type_pass","no_new_queue_pass","no_external_delivery_pass","no_budget_change_pass","no_provider_change_pass","no_secret_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase10_4_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    state="BLOCKED" if any(v is False for v in vals) else "UNKNOWN" if any(v is None for v in vals) else "INCOMPLETE" if s.get("completion_evidence_present") is not True else "READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
