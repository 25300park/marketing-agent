from src.orchestration.runtime_qa_classification import classify_qa_state
assert classify_qa_state(score=99,blocking_findings=["critical"],evidence_complete=True,integrity_valid=True,service_available=True)["qa_state"]=="FAIL"
assert classify_qa_state(score=80,blocking_findings=[],evidence_complete=True,integrity_valid=True,service_available=True)["qa_state"]=="PASS"
print("P1010_TASK_13_CLASSIFICATION = PASS")