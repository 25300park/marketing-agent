from executive_execution_authorization_state import build_execution_authorization_state
r=build_execution_authorization_state(authorization_state="AUTHORIZED",authorization_origin="HUMAN_MANUAL")
assert r["authorization_state"]=="AUTHORIZED" and r["execution_performed"] is False
print("P912_TASK_12_STATE = PASS")