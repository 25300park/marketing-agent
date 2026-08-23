def integrate_publish_authorization(*,publish_authorization_record_id,authorization_state):
    return {"publish_authorization_record_id":publish_authorization_record_id,"authorization_state":str(authorization_state or "UNKNOWN").upper(),"read_only":True}
