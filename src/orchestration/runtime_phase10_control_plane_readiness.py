def evaluate_phase10_completion_readiness(**checks):
    required=("phase_inventory_complete","cross_phase_compatibility_valid","lineage_valid","state_consistent","evidence_complete","audit_integrity_valid","authority_boundary_valid","execution_boundary_valid","safety_boundary_valid","regression_valid")
    vals=[checks.get(k) for k in required]
    if any(v is False for v in vals): state="BLOCKED"
    elif any(v is None for v in vals): state="UNKNOWN"
    elif all(v is True for v in vals): state="READY"
    else: state="INCOMPLETE"
    return {"completion_state":state,"completion_ready":state=="READY","blocking_reasons":[k for k in required if checks.get(k) is False]}
