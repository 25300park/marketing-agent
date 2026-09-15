def build_wordpress_connector_adapter(*,base_url,credential_ref,live_enabled=False):
    ready=bool(base_url and credential_ref)
    return {"connector":"WORDPRESS","base_url":base_url,"credential_ref":credential_ref,"connector_state":"READY" if ready else "BLOCKED","live_enabled":bool(live_enabled),"external_call_performed":False}
