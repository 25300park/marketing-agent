from src.orchestration.runtime_execution_context_authorization import bind_authorization
r=bind_authorization(source_authorization_id="a1",authorization_state="AUTHORIZED")
assert r["binding_state"]=="VALID"
print("P107_TASK_04_AUTHORIZATION = PASS")