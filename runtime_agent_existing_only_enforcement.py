def enforce_existing_agent_only(*,existing_agent,adapter_only):
    valid=bool(existing_agent) and bool(adapter_only)
    return {"enforcement_state":"VALID" if valid else "BLOCKED","existing_agent":bool(existing_agent),"adapter_only":bool(adapter_only)}
