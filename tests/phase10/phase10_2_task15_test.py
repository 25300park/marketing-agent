from src.orchestration.runtime_agent_duplicate_detection import detect_agent_duplicates
rows=[{"agent_id":"AGENT.CONTENT","runtime_target":"content_runtime","service_ref":"content_service"},{"agent_id":"AGENT.CONTENT","runtime_target":"content_runtime2","service_ref":"content_service2"}]
r=detect_agent_duplicates(rows)
assert r["duplicate_blocked"] is True and r["conflict_code"]=="AGENT_MAPPING_CONFLICT"
print("P102_TASK_15_DUPLICATE = PASS")