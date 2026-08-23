def validate_runtime_lineage(*,source_decision_id,source_authorization_id,authorization_state):
    valid=bool(source_decision_id) and bool(source_authorization_id) and str(authorization_state).upper()=="AUTHORIZED"
    return {"lineage_state":"VALID" if valid else "BLOCKED","source_decision_id":source_decision_id,"source_authorization_id":source_authorization_id}
