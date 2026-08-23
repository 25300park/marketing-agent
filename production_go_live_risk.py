def classify_go_live_risk(*,security_failure,build_identity_failure,database_failure,backup_rollback_incomplete,connector_degraded,other_blockers):
    if security_failure or build_identity_failure or database_failure:
        risk="CRITICAL"
    elif backup_rollback_incomplete or int(other_blockers or 0)>0:
        risk="HIGH"
    elif connector_degraded:
        risk="MEDIUM"
    else:
        risk="LOW"
    return {"risk":risk,"acceptable":risk in ("LOW","MEDIUM")}
