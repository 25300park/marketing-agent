def bind_existing_agent_services(*,existing_agent_ids,required_agent_ids):
    existing=set(existing_agent_ids or []); required=set(required_agent_ids or [])
    missing=sorted(required-existing)
    extras=sorted(existing-required)
    return {"binding_state":"VALID" if not missing else "BLOCKED","missing_agent_ids":missing,"extra_agent_ids":extras,"new_agent_created":False,"existing_only":True}
