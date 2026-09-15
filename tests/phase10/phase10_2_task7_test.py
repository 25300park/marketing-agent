from src.orchestration.runtime_agent_availability import build_agent_availability
r=build_agent_availability(source_state="available")
assert r["availability_state"]=="AVAILABLE"
print("P102_TASK_07_AVAILABILITY = PASS")