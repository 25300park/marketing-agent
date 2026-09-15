from src.orchestration.runtime_controlled_dispatch_agent_resolver import resolve_existing_agent
r=resolve_existing_agent("AGENT.CONTENT")
assert r["resolved"] is True and r["existing_agent"] is True
print("P106_TASK_05_AGENT_RESOLVER = PASS")