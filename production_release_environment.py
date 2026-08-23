def evaluate_environment_readiness(*,environment,debug,test_mode,production_db_bound,production_credentials_bound,production_connectors_bound,runtime_configuration_valid):
    ok=(str(environment).lower()=="production" and debug is False and test_mode is False and production_db_bound and production_credentials_bound and production_connectors_bound and runtime_configuration_valid)
    return {"environment_state":"PASS" if ok else "BLOCKED","environment":environment}
