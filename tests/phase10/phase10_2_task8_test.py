from src.orchestration.runtime_agent_binding import validate_runtime_target_binding
r=validate_runtime_target_binding(existing_source_ref="content_agent",runtime_target="content_runtime",service_ref="content_service")
assert r["binding_state"]=="VALID"
print("P102_TASK_08_TARGET_BINDING = PASS")