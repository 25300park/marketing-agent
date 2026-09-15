from src.foundations.runtime_agent_adapter_contracts import CANONICAL_AGENT_IDS
def resolve_existing_agent(agent_id):
    aid=str(agent_id or "").upper()
    valid=aid in set(CANONICAL_AGENT_IDS)
    return {"agent_id":aid,"resolved":valid,"existing_agent":valid}
