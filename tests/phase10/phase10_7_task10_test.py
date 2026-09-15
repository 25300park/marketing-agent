from runtime_execution_context_target import bind_execution_target
r=bind_execution_target(work_type="PREPARE_CONTENT",agent_id="AGENT.CONTENT",service_ref="content_service")
assert r["binding_state"]=="VALID"
print("P107_TASK_10_TARGET = PASS")