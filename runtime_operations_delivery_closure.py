def integrate_delivery_closure(*,delivery_closure_record_id,closure_state):
    return {"delivery_closure_record_id":delivery_closure_record_id,"closure_state":str(closure_state or "UNKNOWN").upper(),"read_only":True}
