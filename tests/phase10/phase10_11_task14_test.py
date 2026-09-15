from src.orchestration.runtime_ceo_decision_evidence import build_ceo_decision_evidence_record
r=build_ceo_decision_evidence_record(decision_evidence_record_id="de1",ceo_review_id="cr1",runtime_result_id="res1",decision_evidence_refs=["d2","d1"],recorded_at="t1")
assert r["immutable"] is True and r["decision_evidence_refs"]==["d1","d2"]
print("P1011_TASK_14_DECISION_EVIDENCE = PASS")