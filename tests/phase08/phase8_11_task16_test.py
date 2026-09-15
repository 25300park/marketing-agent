from src.foundations.executive_policy_archive_read_model import build_archive_read_model
r=build_archive_read_model([{"policy_id":"p1","version":"v1","lifecycle_state":"RETIRED"}])
assert r["summary"]["total_archived"]==1 and r["summary"]["retired"]==1
print("EI_81116_READ_MODEL_GATE_PASS = True")