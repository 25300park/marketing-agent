from executive_kpi_console_dimensions import build_kpi_dimension_breakdown
r=build_kpi_dimension_breakdown([{"dimension":"channel","value":"Meta"},{"dimension":"region","value":"BGC"}])
assert r[0]["dimension"]=="channel"
print("P93_TASK_10_DIMENSIONS = PASS")