from executive_kpi_console_window import build_kpi_observation_window
r=build_kpi_observation_window(start_at="2026-08-01",end_at="2026-08-31",label="August")
assert r["label"]=="August" and r["read_only"] is True
print("P93_TASK_09_WINDOW = PASS")