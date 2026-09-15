from src.foundations.runtime_agent_adapter_contracts import CANONICAL_AGENT_IDS
def map_canonical_agent(*,source_name,canonical_agent_id):
    aid=str(canonical_agent_id).upper()
    return {"source_name":str(source_name),"canonical_agent_id":aid,"mapping_state":"VALID" if aid in set(CANONICAL_AGENT_IDS) else "BLOCKED"}
