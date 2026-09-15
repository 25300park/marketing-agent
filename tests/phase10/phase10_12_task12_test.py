from src.orchestration.runtime_publisher_output import intake_publisher_gate_output
r=intake_publisher_gate_output({"state":"PUBLISH_READY","blocking_findings":[],"warnings":[],"evidence_refs":["e1"]})
assert r["intake_state"]=="VALID"
print("P1012_TASK_12_OUTPUT = PASS")