from runtime_agent_capabilities import build_agent_capabilities
r=build_agent_capabilities("AGENT.DATA")
assert "READ_MARKETING_METRICS" in r["supported_work_types"]
print("P102_TASK_05_CAPABILITIES = PASS")