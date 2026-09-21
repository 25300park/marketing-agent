from pathlib import Path

api = Path("api.py").read_text(
    encoding="utf-8",
    errors="ignore",
)

service = Path("feedback_loop_service.py").read_text(
    encoding="utf-8",
    errors="ignore",
)

assert "def _ops007_feedback_loop_service():" in api
assert "/feedback-loop'" in api
assert "/feedback-loop/run'" in api
assert "ContentPerformanceLearningStore" in api
assert "learning_db.exists()" in api

assert "create_optimization_proposal" not in service
assert "execute_approved_optimization" not in service
assert "optimization_service" not in service
assert "publish_content(" not in service
assert "requests." not in service.lower()
assert "httpx." not in service.lower()

print("OPS007C2_API_EXPLICIT_RUN_ROUTE_PASS = True")
print("OPS007C2_EXISTING_LEARNING_STORAGE_ONLY_PASS = True")
print("OPS007C2_NO_OPTIMIZATION_SERVICE_DEPENDENCY_PASS = True")
print("OPS007C2_NO_PROVIDER_NETWORK_PASS = True")
print("OPS007C2_API_WIRING_TEST = PASS")
