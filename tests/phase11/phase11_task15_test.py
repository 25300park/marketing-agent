from src.orchestration.production_runtime_failure_boundary import classify_runtime_failure_boundary
assert classify_runtime_failure_boundary(failure_type="PROVIDER_TRANSIENT",authorization_valid=True)["boundary_state"]=="MANUAL_REVIEW"
assert classify_runtime_failure_boundary(failure_type="AUTHORIZATION_INVALID",authorization_valid=False)["boundary_state"]=="BLOCKED"
print("PHASE11_TASK_15_FAILURE_BOUNDARY = PASS")