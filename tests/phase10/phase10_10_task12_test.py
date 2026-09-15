from src.orchestration.runtime_qa_normalization import normalize_qa_result
r=normalize_qa_result({"state":"PASS","score":90,"findings":["ok"],"blocking_findings":[],"warnings":[],"evidence_refs":["e2","e1"]})
assert r["normalized"] is True and r["evidence_refs"]==["e1","e2"]
print("P1010_TASK_12_NORMALIZATION = PASS")