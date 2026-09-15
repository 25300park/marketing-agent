from src.orchestration.runtime_publish_execution_authorization_intake import intake_publish_authorization
r=intake_publish_authorization({"publish_authorization_record_id":"pa1","authorization_state":"AUTHORIZED","immutable":True,"publish_executed":False,"expires_at":"2026-08-25T00:00:00+00:00"})
assert r["intake_state"]=="VALID"
print("P1015_TASK_02_AUTH_INTAKE = PASS")