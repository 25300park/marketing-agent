from src.foundations.executive_policy_outcome_read_model import build_policy_outcome_read_model
r=build_policy_outcome_read_model([{"proposal_id":"p1","closure_state":"READY_TO_CLOSE"}])
assert r["summary"]["total_outcomes"]==1 and r["summary"]["ready_to_close"]==1
print("EI_81016_READ_MODEL_GATE_PASS = True")