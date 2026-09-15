def build_agent_availability(*,source_state):
    s=str(source_state or "unknown").upper()
    if s not in ("AVAILABLE","DEGRADED","DISABLED"): s="UNKNOWN"
    return {"availability_state":s}
