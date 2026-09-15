from src.foundations.executive_corrective_governance_read_model import build_corrective_governance_read_model
r=build_corrective_governance_read_model([{"record_id":"cr1","closure_state":"CLOSURE_READY","confidence":1.0}])
assert r["summary"]["total_records"]==1 and r["summary"]["closure_ready_records"]==1
print("EI_81916_READ_MODEL_GATE_PASS = True")