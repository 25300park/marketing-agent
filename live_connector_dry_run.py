from copy import deepcopy
def execute_dry_run(*,connector,provider_payload,credential_ref):
    ready=bool(connector and provider_payload and credential_ref)
    return {"connector":str(connector).upper(),"dry_run_state":"PASS" if ready else "BLOCKED","provider_payload_preview":deepcopy(provider_payload),"credential_ref":credential_ref,"external_call_performed":False,"live_enabled":False}
