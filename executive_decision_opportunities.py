OPPORTUNITY_VERSION = "EXECUTIVE_DECISION_OPPORTUNITIES/v1"
def detect_opportunity(*, signal_type, health_state, freshness):
    if freshness!="FRESH": return {"detected":False,"reason":"FRESH_DATA_REQUIRED"}
    if health_state not in ("HEALTHY","WATCH"): return {"detected":False,"reason":"HEALTH_NOT_ELIGIBLE"}
    d=signal_type in ("PERFORMANCE_IMPROVEMENT","EFFICIENCY_IMPROVEMENT","OPPORTUNITY")
    return {"detected":d,"reason":"OPPORTUNITY_SIGNAL" if d else "NO_OPPORTUNITY"}
