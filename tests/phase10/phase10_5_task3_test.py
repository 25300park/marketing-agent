from src.orchestration.runtime_dispatch_request_state import validate_request_state
assert validate_request_state("READY")["state_valid"] is True
assert validate_request_state("DRAFT")["state_valid"] is False
print("P105_TASK_03_REQUEST_STATE = PASS")