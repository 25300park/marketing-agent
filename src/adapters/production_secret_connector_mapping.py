def map_connector_credential_reference(*,connector,credential_ref,allowed_connectors):
    allowed={str(x).upper() for x in (allowed_connectors or [])}
    valid=bool(credential_ref) and str(connector).upper() in allowed
    return {"connector":str(connector).upper(),"credential_ref":credential_ref,"mapping_state":"READY" if valid else "BLOCKED","cross_scope_use_allowed":False}
