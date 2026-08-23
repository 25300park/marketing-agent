def verify_startup(*,process_started,entrypoint_loaded,configuration_valid,database_connection_available,required_secret_refs_available,runtime_health_endpoint_ready):
    ok=all((process_started,entrypoint_loaded,configuration_valid,database_connection_available,required_secret_refs_available,runtime_health_endpoint_ready))
    return {"startup_state":"STARTUP_VERIFIED" if ok else "STARTUP_FAILED"}
