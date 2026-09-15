from src.foundations.runtime_agent_registry_read_model import build_agent_registry_read_model
r=build_agent_registry_read_model([{"agent_id":"AGENT.CONTENT","availability_state":"AVAILABLE"}])
assert r["mode"]=="READ_ONLY_ADAPTER" and r["new_registry_created"] is False
print("P102_TASK_13_READ_MODEL = PASS")