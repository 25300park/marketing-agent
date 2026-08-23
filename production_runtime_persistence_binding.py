def bind_runtime_persistence(*,store_type,existing_store,durable,transactional):
    valid=bool(store_type) and bool(existing_store) and bool(durable) and bool(transactional)
    return {"store_type":store_type,"persistence_state":"READY" if valid else "BLOCKED","duplicate_store_created":False,"existing_store_only":True}
