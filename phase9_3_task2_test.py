from executive_kpi_console_definition_view import build_kpi_definition_view
r=build_kpi_definition_view(metric_id="m1",name="ROAS",unit="ratio",description="Return on ad spend")
assert r["metric_id"]=="m1" and r["read_only"] is True
print("P93_TASK_02_DEFINITION_VIEW = PASS")