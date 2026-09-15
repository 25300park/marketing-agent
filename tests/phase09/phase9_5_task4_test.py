from executive_scenario_console_option import build_strategic_option_view
r=build_strategic_option_view(option_id="o1",scenario_id="s1",label="Increase Budget",readiness="READY")
assert r["option_id"]=="o1" and r["readiness"]=="READY"
print("P95_TASK_04_OPTION = PASS")