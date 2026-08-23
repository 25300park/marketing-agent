def build_corrective_review_case_view(*,case_id,decision_id,outcome_case_id,review_state):
    return {"case_id":str(case_id),"decision_id":str(decision_id),"outcome_case_id":str(outcome_case_id),"review_state":str(review_state).upper(),"read_only":True}
