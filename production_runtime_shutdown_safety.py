def evaluate_shutdown_safety(*,inflight_dispatch_count,inflight_publish_count,transaction_open,flush_complete):
    safe=int(inflight_dispatch_count)==0 and int(inflight_publish_count)==0 and transaction_open is False and flush_complete is True
    return {"shutdown_state":"SAFE" if safe else "BLOCKED","graceful_shutdown_required":True}
