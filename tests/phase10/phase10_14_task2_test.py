from src.orchestration.runtime_publish_authorization_preparation_intake import intake_publish_preparation
r=intake_publish_preparation({"publish_preparation_id":"pp1","preparation_state":"PREPARED","immutable":True,"publish_authorized":False,"publish_executed":False})
assert r["intake_state"]=="VALID"
print("P1014_TASK_02_PREPARATION_INTAKE = PASS")