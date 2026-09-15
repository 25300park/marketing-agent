from src.orchestration.runtime_work_request_gate_binding import snapshot_gate_requirements
r=snapshot_gate_requirements(qa_required=True,ceo_approval_required=True,publisher_gate_required=False)
assert r["immutable_snapshot"] is True
print("P104_TASK_11_GATES = PASS")