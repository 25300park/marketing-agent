from src.api.runtime_agent_registry_api import RuntimeAgentRegistryAPI
api=RuntimeAgentRegistryAPI([{"agent_id":"AGENT.CONTENT","supported_work_types":["PREPARE_CONTENT"],"existing_agent":True,"adapter_only":True}])
assert api.get_agent("AGENT.CONTENT")["ok"] is True
assert api.get_capabilities("AGENT.CONTENT")["data"]==["PREPARE_CONTENT"]
assert not hasattr(api,"create_agent") and not hasattr(api,"delete_agent")
print("P102_TASK_16_API = PASS")