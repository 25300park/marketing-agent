from executive_decision_observation_window import build_observation_window
r=build_observation_window(window_id="w1",decision_id="d1",start_at="2026-08-24",end_at="2026-09-24")
assert r["window_state"]=="PLANNED"
print("EI_8164_OBSERVATION_WINDOW_GATE_PASS = True")