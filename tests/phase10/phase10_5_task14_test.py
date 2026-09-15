from src.orchestration.runtime_dispatch_gate_readiness import evaluate_gate_readiness
r=evaluate_gate_readiness(work_type="PREPARE_CONTENT",qa_required=True,qa_state="PENDING",ceo_required=True,ceo_state="PENDING",publisher_required=False,publisher_state="UNKNOWN")
assert r["gates_ready"] is True
r2=evaluate_gate_readiness(work_type="PREPARE_PUBLISHER_PAYLOAD",qa_required=True,qa_state="PASS",ceo_required=True,ceo_state="APPROVED",publisher_required=True,publisher_state="READY")
assert r2["gates_ready"] is True
print("P105_TASK_14_GATES = PASS")