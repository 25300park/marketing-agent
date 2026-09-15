from src.foundations.runtime_agent_adapter_contracts import CANONICAL_AGENT_IDS
def bind_existing_agent_identity(*,agent_id,runtime_target,service_ref,existing_agent):
    aid=str(agent_id or "").upper()
    valid=aid in set(CANONICAL_AGENT_IDS) and bool(runtime_target) and bool(service_ref) and bool(existing_agent)
    return {"agent_id":aid,"runtime_target":runtime_target,"service_ref":service_ref,"existing_agent":bool(existing_agent),"binding_state":"VALID" if valid else "BLOCKED","retargeting_allowed":False}
