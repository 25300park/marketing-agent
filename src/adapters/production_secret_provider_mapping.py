def map_provider_credential_reference(*,provider,credential_ref,allowed_providers):
    allowed={str(x).upper() for x in (allowed_providers or [])}
    valid=bool(credential_ref) and str(provider).upper() in allowed
    return {"provider":str(provider).upper(),"credential_ref":credential_ref,"mapping_state":"READY" if valid else "BLOCKED","cross_scope_use_allowed":False}
