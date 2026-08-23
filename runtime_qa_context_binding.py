def bind_qa_execution_context(*,execution_context_id,immutable,context_fingerprint):
    valid=bool(execution_context_id) and bool(immutable) and bool(context_fingerprint)
    return {"execution_context_id":execution_context_id,"context_fingerprint":context_fingerprint,"binding_state":"VALID" if valid else "BLOCKED"}
