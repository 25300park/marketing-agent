def evaluate_publisher_gate_scenario(*,publisher_gate_id,publisher_ready,qa_pass,ceo_approved):
    ok=bool(publisher_gate_id and publisher_ready and qa_pass and ceo_approved)
    return {"acceptance_state":"PASS" if ok else "FAIL","publisher_state":"PUBLISHER_READY" if ok else "BLOCKED"}
