def recheck_authorization_validity(*,authorization_state,expired,superseded,revoked):
    valid=str(authorization_state).upper()=="AUTHORIZED" and not expired and not superseded and not revoked
    return {"authorization_valid":valid,"expired":bool(expired),"superseded":bool(superseded),"revoked":bool(revoked)}
