from src.foundations.runtime_api_contracts import RUNTIME_API_ROUTES
assert ("POST","/api/runtime/work-requests") in RUNTIME_API_ROUTES
assert ("POST","/api/runtime/dispatch") not in RUNTIME_API_ROUTES
print("P101_TASK_17_API_CONTRACT = PASS")