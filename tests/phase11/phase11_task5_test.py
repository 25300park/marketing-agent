from src.orchestration.production_runtime_entrypoint import build_production_runtime_entrypoint
r=build_production_runtime_entrypoint(entrypoint_name="production_runtime",wsgi_target="wsgi:app",server_adapter="waitress",production_mode=True)
assert r["entrypoint_state"]=="READY" and r["duplicate_runtime_engine_created"] is False
print("PHASE11_TASK_05_ENTRYPOINT = PASS")