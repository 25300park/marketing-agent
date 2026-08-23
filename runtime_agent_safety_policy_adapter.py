def bind_existing_safety_policy(*,agent_id,safety_policy_ref):
    valid=bool(agent_id) and bool(safety_policy_ref)
    return {"agent_id":str(agent_id).upper(),"safety_policy_ref":safety_policy_ref,"binding_state":"VALID" if valid else "BLOCKED","new_policy_created":False}
