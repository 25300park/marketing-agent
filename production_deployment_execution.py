def evaluate_deployment_execution_boundary(*,request_ready,human_authorized,existing_runtime_adapter,new_runtime_engine,new_deployment_engine):
    ok=bool(request_ready and human_authorized and existing_runtime_adapter and not new_runtime_engine and not new_deployment_engine)
    return {"execution_boundary_state":"AUTHORIZED" if ok else "BLOCKED","execution_mode":"EXISTING_RUNTIME_ADAPTER" if ok else "NONE","auto_deploy_allowed":False}
