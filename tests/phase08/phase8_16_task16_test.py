from src.foundations.executive_decision_outcome_read_model import build_decision_outcome_read_model
r=build_decision_outcome_read_model([{"case_id":"f1","readiness":"READY","effectiveness":"EFFECTIVE","confidence":.9}])
assert r["summary"]["total_cases"]==1 and r["summary"]["ready_cases"]==1
print("EI_81616_READ_MODEL_GATE_PASS = True")