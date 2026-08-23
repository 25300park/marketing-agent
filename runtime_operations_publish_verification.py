def integrate_publish_verification(*,publish_verification_record_id,verification_state):
    return {"publish_verification_record_id":publish_verification_record_id,"verification_state":str(verification_state or "UNKNOWN").upper(),"read_only":True}
