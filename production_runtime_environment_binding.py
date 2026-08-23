def bind_production_environment(*,environment,app_env,debug,test_mode):
    valid=str(environment).lower()=="production" and str(app_env).lower()=="production" and debug is False and test_mode is False
    return {"environment":environment,"app_env":app_env,"debug":debug,"test_mode":test_mode,"environment_binding_state":"VALID" if valid else "BLOCKED","read_only":True}
