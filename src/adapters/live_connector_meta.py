def build_meta_connector_adapter(*,page_id,credential_ref,live_enabled=False):
    ready=bool(page_id and credential_ref)
    return {"connector":"META","page_id":page_id,"credential_ref":credential_ref,"connector_state":"READY" if ready else "BLOCKED","live_enabled":bool(live_enabled),"external_call_performed":False}
