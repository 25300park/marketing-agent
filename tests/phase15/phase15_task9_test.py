from production_operations_incident_classification import classify_incident
r=classify_incident(failure_code="PROVIDER_RATE_LIMITED")
assert r["incident_type"]=="PROVIDER" and r["classification_state"]=="CLASSIFIED"
print("PHASE15_TASK_09_INCIDENT_CLASSIFICATION = PASS")