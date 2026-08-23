def evaluate_qa_scenario(*,qa_record_id,qa_decision,qa_authorized):
    d=str(qa_decision).upper()
    valid=bool(qa_record_id and qa_authorized and d in ("PASS","FAIL"))
    return {"acceptance_state":"PASS" if valid else "FAIL","qa_state":d if valid else "BLOCKED","next_stage_allowed":bool(valid and d=="PASS")}
