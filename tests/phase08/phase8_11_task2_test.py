from executive_policy_closure_record import build_policy_closure_record
r=build_policy_closure_record(closure_id="c1",proposal_id="p1",closure_state="READY_TO_CLOSE",effectiveness="EFFECTIVE",evidence_refs=["b","a","a"])
assert r["authority"]=="HUMAN_CONFIRMED" and r["evidence_refs"]==["a","b"]
print("EI_8112_CLOSURE_RECORD_GATE_PASS = True")