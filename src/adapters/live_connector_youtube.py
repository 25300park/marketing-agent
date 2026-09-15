def build_youtube_connector_adapter(*,channel_id,credential_ref,live_enabled=False):
    ready=bool(channel_id and credential_ref)
    return {"connector":"YOUTUBE","channel_id":channel_id,"credential_ref":credential_ref,"connector_state":"READY" if ready else "BLOCKED","live_enabled":bool(live_enabled),"external_call_performed":False}
