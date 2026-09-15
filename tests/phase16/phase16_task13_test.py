from src.ops.operations_console_audit import build_audit_evidence_console
r=build_audit_evidence_console([{"event_type":"INCIDENT_OPENED","evidence_refs":["e1"]}])
assert r["console_state"]=="READY" and r["secret_value_visible"] is False
print("PHASE16_TASK_13_AUDIT = PASS")