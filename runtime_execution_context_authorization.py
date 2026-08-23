def bind_authorization(*,source_authorization_id,authorization_state):
    valid=bool(source_authorization_id) and str(authorization_state or "").upper()=="AUTHORIZED"
    return {"source_authorization_id":source_authorization_id,"binding_state":"VALID" if valid else "BLOCKED","immutable":True}
