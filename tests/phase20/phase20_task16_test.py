from production_go_live_risk import classify_go_live_risk
assert classify_go_live_risk(security_failure=False,build_identity_failure=False,database_failure=False,backup_rollback_incomplete=False,connector_degraded=False,other_blockers=0)["risk"]=="LOW"
assert classify_go_live_risk(security_failure=True,build_identity_failure=False,database_failure=False,backup_rollback_incomplete=False,connector_degraded=False,other_blockers=0)["risk"]=="CRITICAL"
print("PHASE20_TASK_16_RISK = PASS")