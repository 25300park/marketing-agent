def build_runtime_gate_binding(*,work_type,qa_required,ceo_approval_required,publisher_gate_required):
    return {"work_type":str(work_type).upper(),"qa_required":bool(qa_required),"ceo_approval_required":bool(ceo_approval_required),"publisher_gate_required":bool(publisher_gate_required),"existing_gates_only":True}
