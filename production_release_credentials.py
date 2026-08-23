def evaluate_credential_readiness(*,required_refs_present,scope_valid,environment_valid,not_expired,resolver_ready,redaction_enabled):
    ok=all((required_refs_present,scope_valid,environment_valid,not_expired,resolver_ready,redaction_enabled))
    return {"credential_state":"PASS" if ok else "BLOCKED","secret_values_in_manifest":False}
