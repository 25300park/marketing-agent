from src.adapters.executive_scenario_console_phase8_adapter import adapt_phase8_scenario_read_model
src={"scenario_id":"s1","question":"Q","options":[{"option_id":"o1","display_rank":1,"readiness":"READY"}]}
r=adapt_phase8_scenario_read_model(src)
assert r["source_phase"]=="PHASE8" and r["scenario_recalculation_performed"] is False and r["option_generation_performed"] is False
print("P95_TASK_14_PHASE8_ADAPTER = PASS")