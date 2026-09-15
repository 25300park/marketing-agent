from executive_scenario_console_cost import build_cost_resource_view
r=build_cost_resource_view(cost_estimate=10000,currency="PHP",resource_level="MEDIUM",source_ref="c1")
assert r["currency"]=="PHP" and r["resource_level"]=="MEDIUM"
print("P95_TASK_07_COST = PASS")