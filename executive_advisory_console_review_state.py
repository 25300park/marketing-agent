def build_advisory_review_state(*,advisory_id,review_state,reviewer_role):
    state=str(review_state or "UNKNOWN").upper()
    return {"advisory_id":str(advisory_id),"review_state":state,"reviewer_role":str(reviewer_role),"execution_authority":"NONE","business_state_mutation":False}
