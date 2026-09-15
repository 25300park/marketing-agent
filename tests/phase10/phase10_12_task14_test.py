from src.orchestration.runtime_publisher_evidence_record import build_publisher_evidence_record
r=build_publisher_evidence_record(publisher_evidence_record_id="pe1",publisher_review_id="pr1",runtime_result_id="res1",evidence_refs=["e2","e1"],validation_findings=["ok"],blocking_findings=[],recorded_at="t1")
assert r["immutable"] is True and r["evidence_refs"]==["e1","e2"]
print("P1012_TASK_14_EVIDENCE_RECORD = PASS")