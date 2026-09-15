from src.stores.production_runtime_persistence_binding import bind_runtime_persistence
r=bind_runtime_persistence(store_type="sqlite",existing_store=True,durable=True,transactional=True)
assert r["persistence_state"]=="READY" and r["duplicate_store_created"] is False
print("PHASE11_TASK_06_PERSISTENCE = PASS")