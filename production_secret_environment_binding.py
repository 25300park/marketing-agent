def bind_environment_variable_reference(*,credential_ref,environment,env_var_name,env_var_present):
    ready=bool(credential_ref and environment and env_var_name and env_var_present)
    return {"credential_ref":credential_ref,"environment":environment,"env_var_name":env_var_name,"binding_state":"READY" if ready else "BLOCKED","secret_value_persisted":False}
