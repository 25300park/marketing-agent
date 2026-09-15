from executive_scenario_console_dependencies import build_dependency_view
r=build_dependency_view([{"dependency_id":"d2","state":"READY"},{"dependency_id":"d1","state":"READY"}])
assert r[0]["dependency_id"]=="d1"
print("P95_TASK_08_DEPENDENCIES = PASS")