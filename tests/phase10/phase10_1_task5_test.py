from src.foundations.runtime_authorization_binding_contracts import validate_runtime_authorization_binding
r=validate_runtime_authorization_binding(source_authorization_id="a1",authorization_state="AUTHORIZED",authorization_origin="HUMAN_MANUAL")
assert r["binding_state"]=="VALID"
print("P101_TASK_05_AUTH_BINDING = PASS")