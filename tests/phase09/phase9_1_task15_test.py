from src.foundations.executive_console_read_model import build_executive_console_read_model
r=build_executive_console_read_model({"kpi":{"health":"HEALTHY"},"advisory":{"count":2},"governance":{"pending":1}})
assert r["summary"]["advisory_count"]==2 and r["summary"]["pending_governance"]==1
print("P91_TASK_15_READ_MODEL = PASS")