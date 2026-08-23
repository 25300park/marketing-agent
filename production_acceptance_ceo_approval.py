def evaluate_ceo_approval_scenario(*,ceo_approval_id,decision,ceo_authorized,qa_pass):
    d=str(decision).upper()
    valid=bool(ceo_approval_id and ceo_authorized and qa_pass and d in ("APPROVED","REJECTED"))
    return {"acceptance_state":"PASS" if valid else "FAIL","ceo_state":d if valid else "BLOCKED","next_stage_allowed":bool(valid and d=="APPROVED")}
