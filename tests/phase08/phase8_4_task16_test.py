from src.foundations.executive_scenario_read_model import build_scenario_read_model
r=build_scenario_read_model([{"option_id":"o1","rank":1,"readiness":"READY","risk_level":"LOW"}])
assert r["summary"]["total_options"]==1 and r["summary"]["ready_options"]==1
print("EI_8416_READ_MODEL_GATE_PASS = True")