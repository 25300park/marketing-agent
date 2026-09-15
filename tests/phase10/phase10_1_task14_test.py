from src.foundations.runtime_failure_contracts import build_runtime_failure
r=build_runtime_failure(code="WORK_TYPE_NOT_ALLOWED",reason="blocked")
assert r["code"]=="WORK_TYPE_NOT_ALLOWED"
print("P101_TASK_14_FAILURE = PASS")