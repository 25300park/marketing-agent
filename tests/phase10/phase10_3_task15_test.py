from src.orchestration.runtime_command_mapping_conflicts import detect_mapping_conflict
r=detect_mapping_conflict([{"source_command_id":"cmd1","work_type":"PREPARE_CONTENT","target_agent":"AGENT.CONTENT"},{"source_command_id":"cmd1","work_type":"RUN_QA_REVIEW","target_agent":"AGENT.QA"}])
assert r["conflict"] is True
print("P103_TASK_15_CONFLICT = PASS")