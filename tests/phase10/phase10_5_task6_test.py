from src.orchestration.runtime_dispatch_agent import recheck_existing_agent
r=recheck_existing_agent(agent_id="AGENT.CONTENT",existing_agent=True,adapter_only=True)
assert r["agent_valid"] is True
print("P105_TASK_06_AGENT = PASS")