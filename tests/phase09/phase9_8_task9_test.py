from executive_outcome_console_observation_window import build_outcome_observation_window
r=build_outcome_observation_window(start_at="2026-08-01",end_at="2026-08-31",label="August")
assert r["label"]=="August" and r["read_only"] is True
print("P98_TASK_09_OBSERVATION_WINDOW = PASS")