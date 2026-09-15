from src.adapters.live_connector_registry import build_connector_registry
r=build_connector_registry(["WORDPRESS","META","INSTAGRAM","YOUTUBE","TIKTOK"])
assert r["registry_ready"] is True and len(r["connectors"])==5
print("PHASE12_TASK_02_REGISTRY = PASS")