from src.foundations.runtime_agent_registry_contracts import validate_runtime_agent
assert validate_runtime_agent("AGENT.QA")["allowed"] is True
assert validate_runtime_agent("AGENT.NEW")["allowed"] is False
print("P101_TASK_06_AGENT = PASS")