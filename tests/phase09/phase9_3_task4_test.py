from executive_kpi_console_trend import build_kpi_trend_view
r=build_kpi_trend_view(current_value=3.1,previous_value=2.8,trend_state="UP")
assert r["trend_state"]=="UP" and r["delta"]==0.3
print("P93_TASK_04_TREND = PASS")