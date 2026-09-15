from src.foundations.executive_decision_governance_read_model import build_decision_governance_read_model
r=build_decision_governance_read_model([{"decision_id":"d1","readiness":"READY","confidence":1.0}])
assert r["summary"]["total_decisions"]==1 and r["summary"]["ready_decisions"]==1
print("EI_81516_READ_MODEL_GATE_PASS = True")