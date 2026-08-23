def validate_execution_authorization_consistency(*,authorization_state,preparation_state,target_confirmed,parameters_confirmed):
    a=str(authorization_state or "UNKNOWN").upper()
    p=str(preparation_state or "UNKNOWN").upper()
    if a=="AUTHORIZED":
        ok=p=="READY" and bool(target_confirmed) and bool(parameters_confirmed)
        return {"consistency_state":"VALID" if ok else "BLOCKED"}
    if a in ("REJECTED","DEFERRED","EXPIRED","SUPERSEDED"):
        return {"consistency_state":"VALID"}
    return {"consistency_state":"UNKNOWN"}
