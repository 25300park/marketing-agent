def build_corrective_decision_context_view(*,corrective_decision_id,original_decision_id,outcome_case_id,corrective_case_id):
    return {"corrective_decision_id":str(corrective_decision_id),"original_decision_id":str(original_decision_id),"outcome_case_id":str(outcome_case_id),"corrective_case_id":str(corrective_case_id),"read_only":True}
