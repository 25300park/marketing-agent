def evaluate_agent_dispatch_scenario(*,work_request_id,agent_resolved,eligible,dispatch_authorized):
    ok=bool(work_request_id and agent_resolved and eligible and dispatch_authorized)
    return {"acceptance_state":"PASS" if ok else "FAIL","dispatch_state":"DISPATCHED" if ok else "BLOCKED"}
