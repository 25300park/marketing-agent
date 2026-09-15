from src.foundations.runtime_execution_context_contracts import EXECUTION_MODES
def intake_execution_context(context):
    c=dict(context or {})
    mode=str(c.get("execution_mode") or "").upper()
    valid=bool(c.get("execution_context_id")) and bool(c.get("context_fingerprint")) and bool(c.get("immutable")) and mode in set(EXECUTION_MODES)
    return {"execution_context_id":c.get("execution_context_id"),"intake_state":"VALID" if valid else "BLOCKED","execution_mode":mode}
