def assess_residual_risk(*,severity,unresolved_items):
    s=str(severity or "UNKNOWN").upper()
    if unresolved_items and s in ("LOW","NONE"): s="MODERATE"
    return {"residual_risk":s}
