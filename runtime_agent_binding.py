def validate_runtime_target_binding(*,existing_source_ref,runtime_target,service_ref):
    valid=all(bool(str(x).strip()) for x in (existing_source_ref,runtime_target,service_ref))
    return {"binding_state":"VALID" if valid else "AGENT_BINDING_INCOMPLETE","existing_source_ref":existing_source_ref,"runtime_target":runtime_target,"service_ref":service_ref}
