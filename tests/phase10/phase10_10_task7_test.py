from src.orchestration.runtime_qa_evidence import bind_qa_evidence
r=bind_qa_evidence(input_evidence_refs=["i2","i1"],output_evidence_refs=["o2","o1"])
assert r["input_evidence_refs"]==["i1","i2"] and r["output_evidence_refs"]==["o1","o2"]
print("P1010_TASK_07_EVIDENCE = PASS")