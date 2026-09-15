from src.orchestration.runtime_qa_gate_record import build_qa_gate_record
r=build_qa_gate_record(qa_gate_record_id="qg1",qa_evaluation_id="q1",runtime_result_id="res1",execution_context_id="ec1",runtime_request_id="rr1",qa_required=True,qa_state="PASS",qa_score=90,blocking_findings=[],warnings=[],evidence_refs=["e1"],context_fingerprint="cfp",result_fingerprint="rfp",evaluated_at="t1")
assert r["immutable"] is True and r["override_allowed"] is False
print("P1010_TASK_15_GATE_RECORD = PASS")