def integrate_ceo_state(*,ceo_approval_record_id,ceo_state):
    return {"ceo_approval_record_id":ceo_approval_record_id,"ceo_state":str(ceo_state or "UNKNOWN").upper(),"read_only":True}
