def map_gate_requirements(*,work_type):
    w=str(work_type).upper()
    publisher=w=="PREPARE_PUBLISHER_PAYLOAD"
    return {"work_type":w,"qa_required":True,"ceo_approval_required":True,"publisher_gate_required":publisher,"existing_gates_only":True}
