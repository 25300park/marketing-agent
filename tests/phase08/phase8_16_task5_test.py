from executive_actual_outcome_observation import build_actual_outcome_observation
r=build_actual_outcome_observation(observation_id="o1",decision_id="d1",metric="ROAS",value=3.2,observed_at="2026-09-24",evidence_refs=["e2","e1"])
assert r["outcome_state"]=="OBSERVED" and r["evidence_refs"]==["e1","e2"]
print("EI_8165_ACTUAL_OUTCOME_GATE_PASS = True")