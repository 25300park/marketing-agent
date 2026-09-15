from src.foundations.runtime_agent_adapter_contracts import CANONICAL_AGENT_IDS
def validate_agent_registry(rows):
    items=list(rows or [])
    valid=bool(items)
    for x in items:
        if str(x.get("agent_id","")).upper() not in set(CANONICAL_AGENT_IDS): valid=False
        if not x.get("existing_source_ref") or not x.get("runtime_target") or not x.get("service_ref"): valid=False
    return {"registry_state":"VALID" if valid else "BLOCKED","count":len(items)}
