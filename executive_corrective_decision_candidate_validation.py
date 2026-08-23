CANDIDATE_VALIDATION_VERSION = "EXECUTIVE_CORRECTIVE_DECISION_CANDIDATE_VALIDATION/v1"

def validate_corrective_candidates(candidates):
    rows=list(candidates or [])
    if not rows:
        return {"validation_state":"INCOMPLETE","valid_count":0,"total_count":0}
    valid=0
    for item in rows:
        no_exec=str(item.get("execution_authority") or "NONE").upper()=="NONE"
        human=item.get("requires_human_approval") is True
        if item.get("action_id") and no_exec and human:
            valid+=1
    state="VALIDATED" if valid==len(rows) else "DEGRADED" if valid else "BLOCKED"
    return {"validation_state":state,"valid_count":valid,"total_count":len(rows)}
