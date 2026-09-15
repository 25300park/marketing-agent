from src.orchestration.runtime_agent_registry_validator import validate_agent_registry
rows=[{"agent_id":"AGENT.CONTENT","existing_source_ref":"content_agent","runtime_target":"content_runtime","service_ref":"content_service"}]
r=validate_agent_registry(rows)
assert r["registry_state"]=="VALID"
print("P102_TASK_14_VALIDATOR = PASS")