def verify_environment_isolation(**checks):
    required=("production_db_separate","production_secrets_separate","debug_disabled","test_endpoints_disabled")
    failed=[k for k in required if not checks.get(k)]
    return {"isolation_state":"VALID" if not failed else "BLOCKED","failed_checks":failed,"mock_delivery_state":"ALLOWED_DISABLED_OR_SIMULATED"}
