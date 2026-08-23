from executive_kpi_console_comparison import compare_kpi_views
r=compare_kpi_views([{"metric_id":"m1","current_value":3.1},{"metric_id":"m2","current_value":2.2}])
assert len(r)==2 and r[0]["metric_id"]=="m1"
print("P93_TASK_11_COMPARISON = PASS")