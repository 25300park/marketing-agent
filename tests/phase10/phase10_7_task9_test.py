from src.orchestration.runtime_execution_context_agent import bind_existing_agent_identity
r=bind_existing_agent_identity(agent_id="AGENT.CONTENT",runtime_target="content_runtime",service_ref="content_service",existing_agent=True)
assert r["binding_state"]=="VALID"
print("P107_TASK_09_AGENT = PASS")