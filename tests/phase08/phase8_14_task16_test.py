from src.foundations.executive_decision_preparation_read_model import build_decision_preparation_read_model
r=build_decision_preparation_read_model([{"validation_id":"v1","readiness":"READY","confidence":.8}])
assert r["summary"]["total_preparations"]==1 and r["summary"]["ready_preparations"]==1
print("EI_81416_READ_MODEL_GATE_PASS = True")