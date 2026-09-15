def integrate_agent_dispatch(*,agent_id,dispatch_record_id,dispatch_state,execution_context_id):
    valid=all(bool(x) for x in (agent_id,dispatch_record_id,execution_context_id))
    return {"agent_id":agent_id,"dispatch_record_id":dispatch_record_id,"dispatch_state":str(dispatch_state or "UNKNOWN").upper(),"execution_context_id":execution_context_id,"integration_state":"VALID" if valid else "BLOCKED","read_only":True}
