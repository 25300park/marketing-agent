from executive_kpi_console_health import build_kpi_health_view
r=build_kpi_health_view(health="HEALTHY",threshold_ref="t1",source_state="PHASE8")
assert r["health"]=="HEALTHY" and r["reclassified"] is False
print("P93_TASK_05_HEALTH = PASS")