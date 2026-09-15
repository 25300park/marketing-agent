def integrate_publish_preparation(*,publish_preparation_id,preparation_state):
    return {"publish_preparation_id":publish_preparation_id,"preparation_state":str(preparation_state or "UNKNOWN").upper(),"read_only":True}
