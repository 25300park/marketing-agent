def bind_existing_agent_gates(*,agent_id,qa_required,ceo_approval_required,publisher_gate_required):
    return {"agent_id":str(agent_id).upper(),"qa_required":bool(qa_required),"ceo_approval_required":bool(ceo_approval_required),"publisher_gate_required":bool(publisher_gate_required),"existing_gates_only":True,"new_approval_system_created":False}
