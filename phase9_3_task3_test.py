from executive_kpi_console_observation_view import build_kpi_observation_view
r=build_kpi_observation_view(metric_id="m1",current_value=3.1,previous_value=2.8,observed_at="2026-08-23",source_ref="s1")
assert r["current_value"]==3.1 and r["source_ref"]=="s1"
print("P93_TASK_03_OBSERVATION_VIEW = PASS")