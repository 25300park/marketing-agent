def classify_release_risk(*,security_failure,credential_failure,backup_missing,connector_degraded,other_blockers):
    if security_failure or credential_failure:
        risk="CRITICAL"
    elif backup_missing or int(other_blockers or 0)>0:
        risk="HIGH"
    elif connector_degraded:
        risk="MEDIUM"
    else:
        risk="LOW"
    return {"risk":risk,"acceptable":risk in ("LOW","MEDIUM")}
