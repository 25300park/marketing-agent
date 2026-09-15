from src.orchestration.runtime_phase10_control_plane_execution_boundary import verify_publish_execution_integrity
r=verify_publish_execution_integrity(authorization_state="AUTHORIZED",execution_state="EXECUTED",publish_idempotency_key="ik1")
assert r["publish_execution_integrity_valid"] is True
print("P1019_TASK_08_EXECUTION = PASS")