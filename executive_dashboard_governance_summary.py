def build_governance_status_summary(*,pending,blocked,closure_ready,recent_events):
    return {
        "pending":int(pending or 0),
        "blocked":int(blocked or 0),
        "closure_ready":int(closure_ready or 0),
        "recent_events":int(recent_events or 0),
        "read_only":True,
    }
