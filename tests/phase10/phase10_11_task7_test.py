from src.orchestration.runtime_ceo_evidence import bind_ceo_evidence
r=bind_ceo_evidence(input_evidence_refs=["i2","i1"],output_evidence_refs=["o2","o1"],decision_evidence_refs=["d1"])
assert r["input_evidence_refs"]==["i1","i2"]
print("P1011_TASK_07_EVIDENCE = PASS")