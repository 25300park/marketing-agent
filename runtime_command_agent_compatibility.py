from runtime_agent_capabilities import CAPABILITY_MAP
def validate_mapping_compatibility(agent_id,work_type):
    aid=str(agent_id).upper(); wt=str(work_type).upper()
    return {"compatible":wt in set(CAPABILITY_MAP.get(aid,[])),"agent_id":aid,"work_type":wt}
