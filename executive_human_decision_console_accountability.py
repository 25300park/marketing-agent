def build_human_decision_accountability(*,decision_id,decision_maker_role,accountability_owner,review_date):
    return {"decision_id":str(decision_id),"decision_maker_role":str(decision_maker_role),"accountability_owner":str(accountability_owner),"review_date":review_date,"accountability_state":"ACTIVE" if accountability_owner else "UNKNOWN","execution_authority":"NONE"}
