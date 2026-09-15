from src.orchestration.runtime_agent_metadata import build_agent_provider_metadata
r=build_agent_provider_metadata(provider="gemini",model="gemini-3.6-flash",configuration_ref="existing-config")
assert r["read_only"] is True
print("P102_TASK_10_METADATA = PASS")