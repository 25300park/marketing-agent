def integrate_publisher_state(*,publisher_gate_record_id,publisher_state):
    return {"publisher_gate_record_id":publisher_gate_record_id,"publisher_state":str(publisher_state or "UNKNOWN").upper(),"read_only":True}
