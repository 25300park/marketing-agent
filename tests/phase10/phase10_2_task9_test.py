from src.services.runtime_agent_service_binding import validate_service_binding
r=validate_service_binding(agent_id="AGENT.CONTENT",service_ref="content_service")
assert r["service_binding_state"]=="VALID"
print("P102_TASK_09_SERVICE_BINDING = PASS")