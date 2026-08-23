from production_operations_incident_severity import evaluate_incident_severity
assert evaluate_incident_severity(failure_code="DATABASE_UNAVAILABLE",occurrence_count=1,security_boundary_violation=False)["severity"]=="CRITICAL"
assert evaluate_incident_severity(failure_code="PROVIDER_RATE_LIMITED",occurrence_count=1,security_boundary_violation=False)["severity"] in ("LOW","MEDIUM")
print("PHASE15_TASK_10_INCIDENT_SEVERITY = PASS")