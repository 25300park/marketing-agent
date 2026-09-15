from src.orchestration.runtime_command_agent_mapping import map_work_type_to_agent
r=map_work_type_to_agent("PREPARE_CONTENT")
assert r["target_agent"]=="AGENT.CONTENT"
print("P103_TASK_05_AGENT_MAPPING = PASS")