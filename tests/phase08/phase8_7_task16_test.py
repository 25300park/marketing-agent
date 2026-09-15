from src.foundations.executive_learning_read_model import build_learning_read_model
r=build_learning_read_model([{"learning_id":"l1","lesson_type":"FAILURE_PATTERN"}])
assert r["summary"]["total_learning_items"]==1 and r["summary"]["failure_patterns"]==1
print("EI_8716_READ_MODEL_GATE_PASS = True")