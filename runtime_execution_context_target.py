from runtime_agent_capabilities import CAPABILITY_MAP
def bind_execution_target(*,work_type,agent_id,service_ref):
    aid=str(agent_id or "").upper(); wt=str(work_type or "").upper()
    valid=bool(service_ref) and wt in set(CAPABILITY_MAP.get(aid,[]))
    return {"work_type":wt,"agent_id":aid,"service_ref":service_ref,"binding_state":"VALID" if valid else "BLOCKED","retargeting_allowed":False}
