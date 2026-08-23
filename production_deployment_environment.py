def evaluate_predeploy_environment(*,environment,debug,test_mode,runtime_config_valid,database_ready,credentials_ready,security_ready):
    ok=(str(environment).lower()=="production" and debug is False and test_mode is False and runtime_config_valid and database_ready and credentials_ready and security_ready)
    return {"environment_state":"PASS" if ok else "BLOCKED"}
