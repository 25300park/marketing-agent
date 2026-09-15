from production_acceptance_incidents import evaluate_incident_failure_scenario
r=evaluate_incident_failure_scenario(failure_code="CONNECTOR_UNAVAILABLE",incident_visible=True,recovery_state="RECOVERY_READY",auto_recovery=False)
assert r["acceptance_state"]=="PASS"
r2=evaluate_incident_failure_scenario(failure_code="CREDENTIAL_MISSING",incident_visible=True,recovery_state="BLOCKED",auto_recovery=False)
assert r2["acceptance_state"]=="PASS"
print("PHASE17_TASK_14_INCIDENTS = PASS")