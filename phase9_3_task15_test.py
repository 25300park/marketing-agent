from executive_kpi_console_aggregation import aggregate_kpi_console
r=aggregate_kpi_console([{"metric_id":"m1","health":"HEALTHY","freshness":"FRESH","confidence":.9},{"metric_id":"m2","health":"WARNING","freshness":"STALE","confidence":.7}])
assert r["summary"]["total_metrics"]==2 and r["summary"]["warning_metrics"]==1
print("P93_TASK_15_AGGREGATION = PASS")