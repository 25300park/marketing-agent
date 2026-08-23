def build_execution_authorization_state(*,authorization_state,authorization_origin):
    return {"authorization_state":str(authorization_state or "UNKNOWN").upper(),"authorization_origin":str(authorization_origin or "UNKNOWN").upper(),"auto_authorization":False,"execution_performed":False}
