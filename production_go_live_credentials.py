def evaluate_secret_credential_stability(*,required_refs_present,scope_valid,environment_valid,not_expired,resolver_ready,redaction_active,secret_value_logging,direct_secret_access):
    ok=all((required_refs_present,scope_valid,environment_valid,not_expired,resolver_ready,redaction_active)) and secret_value_logging is False and direct_secret_access is False
    return {"secret_credential_stability":"PASS" if ok else "BLOCKED","secret_value_logging":bool(secret_value_logging),"direct_secret_access":bool(direct_secret_access)}
