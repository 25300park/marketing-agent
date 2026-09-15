from src.orchestration.runtime_agent_mapping import map_canonical_agent
r=map_canonical_agent(source_name="content",canonical_agent_id="AGENT.CONTENT")
assert r["mapping_state"]=="VALID"
print("P102_TASK_03_MAPPING = PASS")