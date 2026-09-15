from production_operations_incident_correlation import correlate_incident
r=correlate_incident(component="PROVIDER",component_id="GEMINI",failure_code="PROVIDER_RATE_LIMITED",existing_incident={"incident_id":"i1","occurrence_count":2,"first_seen_at":"2026-08-24T00:00:00Z"},occurred_at="2026-08-24T00:05:00Z")
assert r["correlation_state"]=="CORRELATED" and r["occurrence_count"]==3
print("PHASE15_TASK_11_INCIDENT_CORRELATION = PASS")