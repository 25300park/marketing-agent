from src.adapters.executive_console_phase8_adapter import adapt_phase8_read_models
r=adapt_phase8_read_models({"kpi":{"health":"HEALTHY"},"advisory":{"count":2},"governance":{"pending":1}})
assert r["source_phase"]=="PHASE8" and r["kpi"]["health"]=="HEALTHY"
print("P91_TASK_14_PHASE8_ADAPTER = PASS")