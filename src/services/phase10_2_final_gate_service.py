import json,hashlib
from copy import deepcopy
from src.foundations.phase10_2_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase10_1_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","phase10_1_contract_compatibility_pass","existing_agent_source_required_pass","canonical_agent_id_required_pass","agent_role_mapping_required_pass","agent_capability_mapping_required_pass","work_type_compatibility_required_pass","runtime_target_binding_required_pass","service_binding_required_pass","existing_gate_binding_required_pass","duplicate_agent_blocked_pass","agent_mapping_conflict_blocked_pass","existing_agent_only_pass","no_new_agent_pass","no_agent_creation_pass","no_agent_deletion_pass","no_agent_replacement_pass","no_duplicate_registry_pass","no_provider_change_pass","no_model_change_pass","no_secret_mutation_pass","no_runtime_dispatch_pass","no_external_delivery_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase10_2_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    state="BLOCKED" if any(v is False for v in vals) else "UNKNOWN" if any(v is None for v in vals) else "INCOMPLETE" if s.get("completion_evidence_present") is not True else "READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
