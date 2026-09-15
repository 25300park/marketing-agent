from src.foundations.executive_adoption_read_model import build_adoption_read_model
r=build_adoption_read_model([{"proposal_id":"p1","readiness":"READY"}])
assert r["summary"]["total_candidates"]==1 and r["summary"]["ready_candidates"]==1
print("EI_8916_READ_MODEL_GATE_PASS = True")