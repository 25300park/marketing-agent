def evaluate_execution_result_scenario(*,execution_context_id,context_bound,result_id,result_captured,result_valid):
    ok=bool(execution_context_id and context_bound and result_id and result_captured and result_valid)
    return {"acceptance_state":"PASS" if ok else "FAIL","result_state":"RESULT_CAPTURED" if ok else "BLOCKED"}
