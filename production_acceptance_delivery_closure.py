def evaluate_delivery_reconciliation_closure_scenario(*,reconciliation_id,verification_pass,resource_consistent,authorization_consistent,execution_consistent):
    valid=bool(reconciliation_id)
    if not valid:
        return {"acceptance_state":"FAIL","closure_state":"BLOCKED"}
    closed=all((verification_pass,resource_consistent,authorization_consistent,execution_consistent))
    return {"acceptance_state":"PASS","closure_state":"CLOSED" if closed else "ATTENTION_REQUIRED"}
