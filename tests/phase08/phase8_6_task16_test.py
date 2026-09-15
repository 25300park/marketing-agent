from src.foundations.executive_review_read_model import build_review_read_model
r=build_review_read_model([{"decision_id":"d1","review_state":"READY","outcome_state":"OFF_TRACK"}])
assert r["summary"]["total_reviews"]==1 and r["summary"]["off_track_reviews"]==1
print("EI_8616_READ_MODEL_GATE_PASS = True")