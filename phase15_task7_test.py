from production_operations_pending_visibility import build_pending_work_visibility
r=build_pending_work_visibility(pending_requests=2,inflight_dispatches=1,pending_results=0,attention_required=1)
assert r["visibility_state"]=="READY" and r["total_open_work"]==4
print("PHASE15_TASK_07_PENDING_VISIBILITY = PASS")