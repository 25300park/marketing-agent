from executive_decision_rationale import build_decision_rationale
r=build_decision_rationale(decision_id="d1",summary="Proceed with option",reason_codes=["VALUE","RISK","VALUE"],evidence_refs=["e2","e1"])
assert r["reason_codes"]==["RISK","VALUE"] and r["evidence_refs"]==["e1","e2"]
print("EI_8153_RATIONALE_GATE_PASS = True")