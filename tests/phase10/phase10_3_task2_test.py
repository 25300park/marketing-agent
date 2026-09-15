from src.orchestration.runtime_command_intake import build_authorized_command_intake
r=build_authorized_command_intake(command_id="cmd1",authorization_id="a1",authorization_state="AUTHORIZED",command_type="CONTENT_REQUEST")
assert r["intake_state"]=="VALID"
print("P103_TASK_02_INTAKE = PASS")