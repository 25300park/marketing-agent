def snapshot_gate_requirements(*,qa_required,ceo_approval_required,publisher_gate_required):
    return {"qa_required":bool(qa_required),"ceo_approval_required":bool(ceo_approval_required),"publisher_gate_required":bool(publisher_gate_required),"immutable_snapshot":True,"gate_approval_performed":False}
