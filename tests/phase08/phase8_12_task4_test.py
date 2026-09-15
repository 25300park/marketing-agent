from executive_policy_case_retrieval import retrieve_policy_cases
idx=[{"knowledge_id":"k1","summary":"roas improved","lesson_type":"SUCCESS_PATTERN","applicability_scope":"campaign"}]
r=retrieve_policy_cases(idx,{"query":"roas","scope":"campaign"})
assert len(r)==1 and r[0]["knowledge_id"]=="k1"
print("EI_8124_RETRIEVAL_GATE_PASS = True")