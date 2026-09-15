from src.foundations.executive_recovery_closure_read_model import build_recovery_closure_read_model
r=build_recovery_closure_read_model({"closures":[{"closure_id":"cl1","closure_state":"CLOSED"}]})
assert r["mode"]=="RECOVERY_CLOSURE_ONLY" and r["auto_close_performed"] is False
print("P918_TASK_16_READ_MODEL = PASS")