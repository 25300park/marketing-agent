from src.adapters.runtime_agent_source_adapter import build_existing_agent_source
r=build_existing_agent_source(agent_id="AGENT.CONTENT",existing_source_ref="content_agent",runtime_target="content_runtime",service_ref="content_service")
assert r["existing_agent"] is True and r["adapter_only"] is True
print("P102_TASK_02_SOURCE = PASS")