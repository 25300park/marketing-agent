CONSTRAINT_VERSION = "EXECUTIVE_CORRECTIVE_DECISION_CONSTRAINTS/v1"

def validate_corrective_constraints(*, actions, authority_status):
    if authority_status=="BLOCKED":
        return {"constraint_state":"BLOCKED","valid_count":0}
    rows=list(actions or [])
    if not rows:
        return {"constraint_state":"INCOMPLETE","valid_count":0}
    valid=0
    for item in rows:
        no_exec=str(item.get("execution_authority") or "NONE").upper()=="NONE"
        no_budget=item.get("requires_budget_change") is not True
        if no_exec and no_budget:
            valid+=1
    state="VALID" if valid==len(rows) else "DEGRADED" if valid else "BLOCKED"
    return {"constraint_state":state,"valid_count":valid,"total_count":len(rows)}
