def recheck_dispatch_authorization(*,authorization_state,expired,revoked,superseded):
    valid=str(authorization_state or "").upper()=="AUTHORIZED" and not expired and not revoked and not superseded
    return {"authorization_current":valid}
