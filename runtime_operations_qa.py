def integrate_qa_state(*,qa_gate_record_id,qa_state):
    return {"qa_gate_record_id":qa_gate_record_id,"qa_state":str(qa_state or "UNKNOWN").upper(),"read_only":True}
