def classify_incident_resolution(*,resolution_state,residual_risk,objective_state):
    r=str(resolution_state).upper(); risk=str(residual_risk).upper(); obj=str(objective_state).upper()
    if r=="RESOLVED" and obj=="ACHIEVED" and risk in ("NONE","LOW"): c="FULLY_RESOLVED"
    elif r=="RESOLVED" and obj=="ACHIEVED" and risk=="MODERATE": c="RESOLVED_WITH_RESIDUAL_RISK"
    elif r=="PARTIALLY_RESOLVED": c="PARTIALLY_RESOLVED"
    elif r=="UNRESOLVED": c="UNRESOLVED"
    else: c="UNKNOWN"
    return {"resolution_class":c}
