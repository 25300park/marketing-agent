from executive_historical_outcome_context import build_historical_outcome_context
r=build_historical_outcome_context(knowledge_id="k1",policy_id="p1",effectiveness="EFFECTIVE",closure_state="READY_TO_CLOSE",evidence_refs=["b","a"])
assert r["evidence_refs"]==["a","b"] and r["effectiveness"]=="EFFECTIVE"
print("EI_81210_OUTCOME_CONTEXT_GATE_PASS = True")