from copy import deepcopy
def build_eligibility_decision(**kwargs):
    r=deepcopy(kwargs)
    checks=("authorization_current","work_type_valid","agent_valid","agent_available","compatibility_valid","parameter_integrity_valid","constraint_integrity_valid","preconditions_valid","dependencies_ready","evidence_complete","gates_ready","idempotency_clear")
    blocking=[k for k in checks if not bool(r.get(k))]
    if not blocking:
        state="ELIGIBLE"
    elif "authorization_current" in blocking:
        state="STALE"
    else:
        state="BLOCKED"
    r["eligibility_state"]=state
    r["blocking_reasons"]=blocking
    r["immutable"]=True
    r["dispatch_performed"]=False
    return r
