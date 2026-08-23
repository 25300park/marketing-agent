def validate_runtime_authorization_binding(*,source_authorization_id,authorization_state,authorization_origin):
    valid=bool(source_authorization_id) and str(authorization_state).upper()=="AUTHORIZED" and str(authorization_origin).upper()=="HUMAN_MANUAL"
    return {"binding_state":"VALID" if valid else "BLOCKED","authorization_origin":str(authorization_origin).upper()}
