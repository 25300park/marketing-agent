from production_operations_failure_intake import intake_failure_event
r=intake_failure_event(component="PROVIDER",component_id="GEMINI",failure_code="PROVIDER_RATE_LIMITED",occurred_at="2026-08-24T00:00:00Z",evidence_refs=["e1"])
assert r["intake_state"]=="ACCEPTED" and r["immutable"] is True
print("PHASE15_TASK_08_FAILURE_INTAKE = PASS")