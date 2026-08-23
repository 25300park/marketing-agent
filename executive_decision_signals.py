from copy import deepcopy
SIGNAL_VERSION = "EXECUTIVE_DECISION_SIGNALS/v1"
def classify_signal(*, kpi_id, current_value, previous_value, health_state, freshness):
    d={"kpi_id":str(kpi_id),"current_value":current_value,"previous_value":previous_value,"health_state":str(health_state or "").upper(),"freshness":str(freshness or "").upper()}
    if current_value is None or previous_value is None: s="DATA_GAP"
    elif d["freshness"] in ("UNKNOWN","EXPIRED"): s="FRESHNESS_RISK"
    elif d["health_state"] in ("CRITICAL","WARNING"): s="RISK"
    elif current_value>previous_value: s="PERFORMANCE_IMPROVEMENT"
    elif current_value<previous_value: s="PERFORMANCE_DECLINE"
    else: s="UNKNOWN"
    return {**deepcopy(d),"signal_type":s}
