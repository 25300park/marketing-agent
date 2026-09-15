from src.orchestration.runtime_agent_existing_only_enforcement import enforce_existing_agent_only
assert enforce_existing_agent_only(existing_agent=True,adapter_only=True)["enforcement_state"]=="VALID"
assert enforce_existing_agent_only(existing_agent=False,adapter_only=False)["enforcement_state"]=="BLOCKED"
print("P102_TASK_17_EXISTING_ONLY = PASS")