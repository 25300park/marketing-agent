def recheck_authorization(*,authorization_state,expired,revoked,superseded):
    valid=str(authorization_state or "").upper()=="AUTHORIZED" and not expired and not revoked and not superseded
    return {"authorization_current":valid,"authorization_state":str(authorization_state or "UNKNOWN").upper(),"expired":bool(expired),"revoked":bool(revoked),"superseded":bool(superseded)}
