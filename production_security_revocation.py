def evaluate_access_revocation(*,identity_enabled,session_active,credential_access_active):
    if not identity_enabled:
        return {"access_state":"REVOKED","session_should_terminate":bool(session_active),"credential_access_should_revoke":bool(credential_access_active)}
    return {"access_state":"ACTIVE","session_should_terminate":False,"credential_access_should_revoke":False}
