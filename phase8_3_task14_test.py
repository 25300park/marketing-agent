from executive_decision_read_model import build_decision_read_model
r=build_decision_read_model([{"recommendation_id":"b","priority":"HIGH","readiness":"READY"},{"recommendation_id":"a","priority":"CRITICAL","readiness":"BLOCKED"}])
assert r["summary"]["total"]==2 and r["summary"]["blocked"]==1
print("EI_8314_READ_MODEL_GATE_PASS = True")