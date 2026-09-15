from executive_corrective_governance_rationale import build_corrective_decision_rationale
r=build_corrective_decision_rationale(record_id="cr1",summary="Approve corrective action",reason_codes=["RISK","VALUE","RISK"],evidence_refs=["e2","e1"])
assert r["reason_codes"]==["RISK","VALUE"] and r["evidence_refs"]==["e1","e2"]
print("EI_8195_RATIONALE_GATE_PASS = True")