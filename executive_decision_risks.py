RISK_VERSION = "EXECUTIVE_DECISION_RISKS/v1"
def detect_risk(*, signal_type, health_state, freshness, lineage_status):
    if lineage_status!="VALID": return {"detected":True,"severity":"CRITICAL","reason":"LINEAGE_NOT_VALID"}
    if freshness in ("EXPIRED","UNKNOWN"): return {"detected":True,"severity":"HIGH","reason":"FRESHNESS_RISK"}
    if health_state=="CRITICAL": return {"detected":True,"severity":"CRITICAL","reason":"CRITICAL_HEALTH"}
    if health_state=="WARNING" or signal_type in ("PERFORMANCE_DECLINE","EFFICIENCY_DECLINE","RISK"): return {"detected":True,"severity":"HIGH","reason":"PERFORMANCE_RISK"}
    return {"detected":False,"severity":"LOW","reason":"NO_RISK"}
