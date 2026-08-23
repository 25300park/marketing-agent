def build_pending_work_visibility(*,pending_requests,inflight_dispatches,pending_results,attention_required):
    total=sum(int(x) for x in (pending_requests,inflight_dispatches,pending_results,attention_required))
    return {"visibility_state":"READY","pending_requests":pending_requests,"inflight_dispatches":inflight_dispatches,"pending_results":pending_results,"attention_required":attention_required,"total_open_work":total}
