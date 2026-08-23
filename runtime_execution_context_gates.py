def bind_execution_gates(*,qa_required,ceo_approval_required,publisher_gate_required):
    return {"qa_required":bool(qa_required),"ceo_approval_required":bool(ceo_approval_required),"publisher_gate_required":bool(publisher_gate_required),"gate_mutation_allowed":False,"immutable":True}
