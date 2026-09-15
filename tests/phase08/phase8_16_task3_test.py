from executive_expected_outcome_binding import bind_expected_outcomes
r=bind_expected_outcomes(decision_id="d1",outcomes=[{"metric":"ROAS","target":3.0},{"metric":"CPL","target":10.0}])
assert r["decision_id"]=="d1" and len(r["expected_outcomes"])==2
print("EI_8163_EXPECTED_OUTCOME_GATE_PASS = True")