from src.orchestration.runtime_agent_role_mapping import map_agent_role
r=map_agent_role("AGENT.CMO")
assert r["role"]=="CMO"
print("P102_TASK_04_ROLE = PASS")