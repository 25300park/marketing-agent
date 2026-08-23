def verify_security_secret_postdeploy(**checks):
    required=("rbac_active","api_authorization_active","qa_boundary_active","ceo_boundary_active","publisher_boundary_active","human_authorization_boundary_active","secret_resolver_ready","redaction_active")
    ok=all(checks.get(k) for k in required) and checks.get("secret_in_logs") is False and checks.get("secret_in_api") is False
    return {"security_postdeploy_state":"PASS" if ok else "BLOCKED","secret_value_exposed":not ok and (checks.get("secret_in_logs") or checks.get("secret_in_api"))}
