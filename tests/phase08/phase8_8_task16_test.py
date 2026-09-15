from src.foundations.executive_policy_change_read_model import build_policy_change_read_model
r=build_policy_change_read_model([{"proposal_id":"p1","readiness":"READY"}])
assert r["summary"]["total_changes"]==1 and r["summary"]["ready_changes"]==1
print("EI_8816_READ_MODEL_GATE_PASS = True")