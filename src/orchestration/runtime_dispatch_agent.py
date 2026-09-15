from src.foundations.runtime_agent_adapter_contracts import CANONICAL_AGENT_IDS
def recheck_existing_agent(*,agent_id,existing_agent,adapter_only):
    aid=str(agent_id or "").upper()
    valid=aid in set(CANONICAL_AGENT_IDS) and bool(existing_agent) and bool(adapter_only)
    return {"agent_id":aid,"agent_valid":valid}
