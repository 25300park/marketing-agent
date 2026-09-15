from src.foundations.executive_execution_authorization_read_model import build_execution_authorization_read_model
r=build_execution_authorization_read_model({"authorizations":[{"authorization_id":"auth1","authorization_state":"AUTHORIZED"}]})
assert r["mode"]=="AUTHORIZATION_ONLY" and r["execution_performed"] is False
print("P912_TASK_16_READ_MODEL = PASS")