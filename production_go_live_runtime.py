def evaluate_runtime_stability(*,runtime_available,startup_healthy,execution_context_valid,result_capture_valid,failure_boundary_valid,uncontrolled_retry,uncontrolled_recovery):
    ok=all((runtime_available,startup_healthy,execution_context_valid,result_capture_valid,failure_boundary_valid)) and uncontrolled_retry is False and uncontrolled_recovery is False
    return {"runtime_stability":"PASS" if ok else "BLOCKED","uncontrolled_retry":bool(uncontrolled_retry),"uncontrolled_recovery":bool(uncontrolled_recovery)}
