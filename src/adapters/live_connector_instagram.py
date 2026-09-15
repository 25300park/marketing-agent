def build_instagram_connector_adapter(*,account_id,credential_ref,live_enabled=False):
    ready=bool(account_id and credential_ref)
    return {"connector":"INSTAGRAM","account_id":account_id,"credential_ref":credential_ref,"connector_state":"READY" if ready else "BLOCKED","live_enabled":bool(live_enabled),"external_call_performed":False}
