from operations_console_agents import build_agent_status_console
agents=[{"agent_id":"01_CMO","availability":"AVAILABLE","health":"HEALTHY"},{"agent_id":"09_QA","availability":"AVAILABLE","health":"HEALTHY"}]
r=build_agent_status_console(agents)
assert r["console_state"]=="READY" and r["new_agent_creation_allowed"] is False
print("PHASE16_TASK_04_AGENTS = PASS")