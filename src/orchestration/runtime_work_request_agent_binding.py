from src.foundations.runtime_agent_adapter_contracts import CANONICAL_AGENT_IDS
def bind_existing_agent(*,agent_id,target_service):
    aid=str(agent_id or "").upper()
    valid=aid in set(CANONICAL_AGENT_IDS) and bool(target_service)
    return {"agent_id":aid,"target_service":target_service,"binding_state":"VALID" if valid else "BLOCKED","existing_agent":valid}
