from executive_review_case_intake import build_review_case
r=build_review_case(review_id="r1",case_id="f1",decision_id="d1",owner_role="CEO",evidence_refs=["b","a","a"])
assert r["review_state"]=="OPEN" and r["evidence_refs"]==["a","b"]
print("EI_8172_REVIEW_CASE_GATE_PASS = True")