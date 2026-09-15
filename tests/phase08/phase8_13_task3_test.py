from src.ops.executive_multicase_evidence import aggregate_multicase_evidence
r=aggregate_multicase_evidence([{"case_id":"b","evidence_refs":["e2"]},{"case_id":"a","evidence_refs":["e1","e1"]}])
assert [x["case_id"] for x in r["cases"]]==["a","b"] and r["evidence_refs"]==["e1","e2"]
print("EI_8133_MULTICASE_GATE_PASS = True")