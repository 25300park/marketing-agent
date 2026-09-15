from src.foundations.executive_controlled_recovery_read_model import build_controlled_recovery_read_model
r=build_controlled_recovery_read_model({"recoveries":[{"recovery_execution_id":"rx1","recovery_state":"SUCCEEDED"}]})
assert r["summary"]["succeeded"]==1 and r["mode"]=="CONTROLLED_RECOVERY_EXECUTION"
print("P917_TASK_16_READ_MODEL = PASS")