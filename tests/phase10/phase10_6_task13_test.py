from src.orchestration.runtime_controlled_dispatch_failure import build_dispatch_failure
r=build_dispatch_failure(code="DISPATCH_TIMEOUT",reason="timeout")
assert r["code"]=="DISPATCH_TIMEOUT"
print("P106_TASK_13_FAILURE = PASS")