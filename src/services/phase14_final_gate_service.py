import json,hashlib
from copy import deepcopy
from src.foundations.phase14_final_gate_contracts import TASK_COVERAGE
REQUIRED_KEYS=("phase13_regression_pass","phase12_regression_pass","phase11_regression_pass","phase10_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","role_permission_registry_ready_pass","rbac_ready_pass","api_authorization_ready_pass","admin_access_boundary_ready_pass","qa_authority_binding_ready_pass","ceo_authority_binding_ready_pass","publisher_authority_binding_ready_pass","human_publish_authorization_boundary_ready_pass","request_security_metadata_ready_pass","rate_limit_boundary_ready_pass","privilege_escalation_guard_ready_pass","role_conflict_detection_ready_pass","security_audit_ready_pass","security_failure_boundary_ready_pass","access_revocation_boundary_ready_pass","security_e2e_readiness_pass","no_new_authority_engine_pass","no_new_approval_engine_pass","no_new_identity_provider_pass","no_new_queue_pass","no_role_self_elevation_pass","no_privilege_escalation_pass","no_cross_role_authority_borrowing_pass","no_admin_implicit_publish_authority_pass","no_qa_bypass_pass","no_ceo_bypass_pass","no_publisher_bypass_pass","no_human_authorization_bypass_pass","no_secret_read_authority_by_default_pass","no_secret_value_return_in_api_pass","no_secret_value_in_audit_pass","no_live_enablement_by_role_alone_pass","no_external_publish_without_full_gate_chain_pass","no_provider_change_pass","no_model_change_pass","no_budget_change_pass","no_phase13_source_mutation_pass","pii_secret_safety_pass","determinism_pass")
def evaluate_phase14_completion(evidence):
    s=deepcopy(evidence or {})
    vals=[(s.get("task_gates") or {}).get(t) for t in TASK_COVERAGE]+[s.get(k) for k in REQUIRED_KEYS]
    if any(v is False for v in vals): state="BLOCKED"
    elif any(v is None for v in vals): state="UNKNOWN"
    elif s.get("completion_evidence_present") is not True: state="INCOMPLETE"
    else: state="READY"
    r={"completion_state":state,"completion_ready":state=="READY","completion_evidence":s}
    r["completion_id"]=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return r
