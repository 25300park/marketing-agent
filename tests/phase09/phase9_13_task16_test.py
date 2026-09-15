from src.foundations.executive_controlled_execution_read_model import build_controlled_execution_read_model
r=build_controlled_execution_read_model({"executions":[{"execution_id":"x1","execution_state":"SUCCEEDED"}]})
assert r["summary"]["succeeded"]==1 and r["mode"]=="CONTROLLED_EXECUTION"
print("P913_TASK_16_READ_MODEL = PASS")