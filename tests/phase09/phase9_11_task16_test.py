from src.foundations.executive_execution_preparation_read_model import build_execution_preparation_read_model
r=build_execution_preparation_read_model({"packets":[{"preparation_id":"ep1","state":"READY"}]})
assert r["mode"]=="PREPARATION_ONLY" and r["execution_authority"]=="NONE"
print("P911_TASK_16_READ_MODEL = PASS")