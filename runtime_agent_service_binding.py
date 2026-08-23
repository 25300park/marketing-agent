def validate_service_binding(*,agent_id,service_ref):
    valid=bool(agent_id) and bool(service_ref)
    return {"agent_id":str(agent_id).upper(),"service_ref":service_ref,"service_binding_state":"VALID" if valid else "BLOCKED"}
