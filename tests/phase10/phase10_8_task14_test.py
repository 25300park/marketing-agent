from src.orchestration.runtime_result_failure import build_result_failure
r=build_result_failure(code="AGENT_EXECUTION_FAILED",reason="failed")
assert r["code"]=="AGENT_EXECUTION_FAILED" and r["immutable"] is True
print("P108_TASK_14_FAILURE = PASS")