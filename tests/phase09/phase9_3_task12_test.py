from executive_kpi_console_exception import build_kpi_exception_view
r=build_kpi_exception_view(metric_id="m1",exception_state="WARNING",message="Below target")
assert r["exception_state"]=="WARNING"
print("P93_TASK_12_EXCEPTION = PASS")