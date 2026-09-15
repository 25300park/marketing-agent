from src.ops.production_security_audit import build_security_audit_event
r=build_security_audit_event(event_type="AUTHORIZATION_DENIED",identity="u1",role="QA",resource_scope="CAMPAIGN",reason="CEO_APPROVE_DENIED")
assert r["immutable"] is True and r["secret_value_stored"] is False
print("PHASE14_TASK_14_AUDIT = PASS")