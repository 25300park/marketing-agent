def resolve_existing_publisher_structure(*,agent_id,service_ref,existing_structure):
    aid=str(agent_id or "").upper()
    valid=aid=="AGENT.PUBLISHER" and bool(service_ref) and bool(existing_structure)
    return {"agent_id":aid,"service_ref":service_ref,"resolved":valid,"new_publisher_system_created":False}
