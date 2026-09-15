from src.foundations.executive_scenario_console_read_model import build_scenario_console_read_model
r=build_scenario_console_read_model({"scenarios":[{"scenario_id":"s1"}],"summary":{"total_scenarios":1}})
assert r["mode"]=="READ_ONLY" and r["business_state_mutation"] is False
print("P95_TASK_16_READ_MODEL = PASS")