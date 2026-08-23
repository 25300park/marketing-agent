def validate_credential_scope(*,credential_scope,requested_scope,credential_environment,runtime_environment):
    valid=(str(credential_scope).upper()==str(requested_scope).upper() and str(credential_environment).lower()==str(runtime_environment).lower())
    return {"scope_state":"VALID" if valid else "BLOCKED","cross_scope_use_allowed":False,"cross_environment_use_allowed":False}
