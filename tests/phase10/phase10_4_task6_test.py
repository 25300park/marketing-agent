from src.orchestration.runtime_work_request_agent_binding import bind_existing_agent
r=bind_existing_agent(agent_id="AGENT.CONTENT",target_service="content_service")
assert r["binding_state"]=="VALID"
print("P104_TASK_06_AGENT_BINDING = PASS")