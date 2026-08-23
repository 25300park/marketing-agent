from executive_kpi_console_drilldown import build_kpi_drilldown_context
r=build_kpi_drilldown_context(company="MRHOMES",channel="Meta",campaign="C1",audience="A1",creative="CR1")
assert r["path"]==["MRHOMES","Meta","C1","A1","CR1"]
print("P93_TASK_13_DRILLDOWN = PASS")