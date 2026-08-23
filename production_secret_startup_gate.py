def evaluate_secret_startup_gate(**checks):
    required=("required_refs_present","environment_match","scope_valid","not_expired","resolver_ready","redaction_ready")
    failed=[k for k in required if not checks.get(k)]
    return {"startup_secret_state":"READY" if not failed else "BLOCKED","blocking_reasons":failed}
