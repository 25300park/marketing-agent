from src.foundations.executive_decision_review_read_model import build_decision_review_read_model
r=build_decision_review_read_model([{"review_id":"r1","readiness":"READY","confidence":.9}])
assert r["summary"]["total_reviews"]==1 and r["summary"]["ready_reviews"]==1
print("EI_81716_READ_MODEL_GATE_PASS = True")