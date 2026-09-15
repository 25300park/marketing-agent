from executive_kpi_console_freshness import build_kpi_freshness_view
r=build_kpi_freshness_view(freshness="FRESH",age_seconds=120)
assert r["freshness"]=="FRESH" and r["age_seconds"]==120
print("P93_TASK_06_FRESHNESS = PASS")