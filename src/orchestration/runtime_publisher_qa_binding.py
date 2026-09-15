def bind_qa_gate_for_publisher(*,qa_gate_record_id,qa_state,immutable,qa_fingerprint):
    state=str(qa_state or "UNKNOWN").upper()
    valid=bool(qa_gate_record_id) and bool(immutable) and bool(qa_fingerprint) and state in ("PASS","NOT_REQUIRED")
    return {"qa_gate_record_id":qa_gate_record_id,"qa_state":state,"qa_fingerprint":qa_fingerprint,"binding_state":"VALID" if valid else "BLOCKED"}
