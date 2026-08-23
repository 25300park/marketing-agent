from runtime_agent_capabilities import CAPABILITY_MAP
def recheck_agent_work_type_compatibility(agent_id,work_type):
    aid=str(agent_id or "").upper(); wt=str(work_type or "").upper()
    return {"agent_id":aid,"work_type":wt,"compatible":wt in set(CAPABILITY_MAP.get(aid,[]))}
