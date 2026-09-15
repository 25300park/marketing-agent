from src.orchestration.runtime_qa_evidence_record import build_qa_evidence_record
r=build_qa_evidence_record(qa_evidence_record_id="qe1",qa_evaluation_id="q1",runtime_result_id="res1",evidence_refs=["e2","e1"],recorded_at="t1")
assert r["immutable"] is True and r["evidence_refs"]==["e1","e2"]
print("P1010_TASK_14_EVIDENCE_RECORD = PASS")