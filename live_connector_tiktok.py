def build_tiktok_connector_boundary(*,account_ref,credential_ref,live_enabled=False,api_capability_confirmed=False):
    if not account_ref or not credential_ref:
        state="BLOCKED"
    elif not api_capability_confirmed:
        state="DRY_RUN_ONLY"
    else:
        state="READY"
    return {"connector":"TIKTOK","account_ref":account_ref,"credential_ref":credential_ref,"boundary_state":state,"live_enabled":bool(live_enabled and api_capability_confirmed),"external_call_performed":False}
