def evaluate_work_request_readiness(**checks):
    required=("mapping_valid","lineage_present","work_type_valid","agent_valid","service_present","parameters_valid","constraints_valid","preconditions_valid","evidence_present","gates_bound","idempotency_present","no_duplicate","no_conflict")
    vals={k:bool(checks.get(k)) for k in required}
    if checks.get("no_conflict") is False:
        state="CONFLICT"
    elif all(vals.values()):
        state="READY"
    elif any(checks.get(k) is False for k in ("mapping_valid","work_type_valid","agent_valid","constraints_valid","preconditions_valid","no_duplicate")):
        state="BLOCKED"
    else:
        state="INCOMPLETE"
    return {"request_state":state,"checks":vals,"dispatch_authorized":False}
