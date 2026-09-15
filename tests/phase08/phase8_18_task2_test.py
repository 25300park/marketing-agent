from executive_corrective_decision_case import build_corrective_decision_case
r=build_corrective_decision_case(corrective_decision_id="cd1",review_id="r1",decision_id="d1",owner_role="CEO",evidence_refs=["b","a","a"])
assert r["case_state"]=="OPEN" and r["evidence_refs"]==["a","b"]
print("EI_8182_CASE_GATE_PASS = True")