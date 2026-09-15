from src.orchestration.runtime_operations_publish_authorization import integrate_publish_authorization
r=integrate_publish_authorization(publish_authorization_record_id="pa1",authorization_state="AUTHORIZED")
assert r["authorization_state"]=="AUTHORIZED"
print("P1018_TASK_09_AUTHORIZATION = PASS")