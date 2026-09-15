from src.foundations.executive_corrective_decision_read_model import build_corrective_decision_read_model
r=build_corrective_decision_read_model([{"corrective_decision_id":"cd1","readiness":"READY","confidence":.9}])
assert r["summary"]["total_cases"]==1 and r["summary"]["ready_cases"]==1
print("EI_81816_READ_MODEL_GATE_PASS = True")