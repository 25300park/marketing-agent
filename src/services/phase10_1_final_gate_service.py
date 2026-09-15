import json,hashlib
from copy import deepcopy
from src.foundations.phase10_1_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","phase9_authorization_binding_required_pass","work_type_allowlist_required_pass","existing_agent_registry_only_pass","parameter_contract_required_pass","constraint_contract_required_pass","precondition_contract_required_pass","evidence_binding_required_pass","idempotency_required_pass","qa_gate_binding_required_pass","ceo_approval_binding_required_pass","publisher_gate_binding_required_pass","no_new_agent_pass","no_duplicate_engine_pass","no_duplicate_queue_pass","no_duplicate_approval_system_pass","no_authorization_bypass_pass","no_qa_bypass_pass","no_ceo_approval_bypass_pass","no_publisher_gate_bypass_pass","no_external_publish_pass","no_external_delivery_pass","no_budget_change_pass","no_provider_change_pass","no_secret_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase10_1_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    state="BLOCKED" if any(v is False for v in vals) else "UNKNOWN" if any(v is None for v in vals) else "INCOMPLETE" if s.get("completion_evidence_present") is not True else "READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
