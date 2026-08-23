def build_outcome_case_view(*,case_id,decision_id,decision_state,source_ref):
    return {"case_id":str(case_id),"decision_id":str(decision_id),"decision_state":str(decision_state).upper(),"source_ref":str(source_ref),"read_only":True}
