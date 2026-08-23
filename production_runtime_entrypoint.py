def build_production_runtime_entrypoint(*,entrypoint_name,wsgi_target,server_adapter,production_mode):
    ready=bool(entrypoint_name and wsgi_target and server_adapter and production_mode)
    return {"entrypoint_name":entrypoint_name,"wsgi_target":wsgi_target,"server_adapter":server_adapter,"entrypoint_state":"READY" if ready else "BLOCKED","duplicate_runtime_engine_created":False,"new_queue_created":False}
