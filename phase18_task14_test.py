from production_release_risk import classify_release_risk
assert classify_release_risk(security_failure=False,credential_failure=False,backup_missing=False,connector_degraded=False,other_blockers=0)["risk"]=="LOW"
assert classify_release_risk(security_failure=True,credential_failure=False,backup_missing=False,connector_degraded=False,other_blockers=0)["risk"]=="CRITICAL"
print("PHASE18_TASK_14_RISK = PASS")