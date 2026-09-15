def resolve_existing_qa_agent(*,agent_id,service_ref,existing_agent):
    aid=str(agent_id or "").upper()
    valid=aid=="AGENT.QA" and bool(service_ref) and bool(existing_agent)
    return {"agent_id":aid,"service_ref":service_ref,"existing_agent":bool(existing_agent),"resolved":valid}
