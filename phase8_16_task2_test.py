from executive_decision_followup_case import build_followup_case
r=build_followup_case(case_id="f1",decision_id="d1",owner_role="CEO",review_due="2026-09-23",evidence_refs=["b","a","a"])
assert r["case_state"]=="OPEN" and r["evidence_refs"]==["a","b"]
print("EI_8162_FOLLOWUP_CASE_GATE_PASS = True")