REQUIRED=("RELEASE_CANDIDATE_MANIFEST_READY","BUILD_IDENTITY_READY","ENVIRONMENT_READINESS","CONFIGURATION_READINESS","DATABASE_READINESS","CREDENTIAL_READINESS","CONNECTOR_READINESS","SECURITY_READINESS","RUNTIME_READINESS","MONITORING_READINESS","CONSOLE_READINESS","BACKUP_READINESS","ROLLBACK_READINESS","RELEASE_RISK_ACCEPTABLE","DEPLOYMENT_PRECONDITIONS_READY","HUMAN_RELEASE_AUTHORIZATION_BOUNDARY_READY")
def evaluate_full_release_readiness(results):
    missing=[k for k in REQUIRED if k not in (results or {})]
    failed=[k for k in REQUIRED if not bool((results or {}).get(k))]
    ok=not missing and not failed
    return {"matrix_state":"PASS" if ok else "FAIL","release_state":"RELEASE_READY" if ok else "BLOCKED","missing":missing,"failed":failed}
