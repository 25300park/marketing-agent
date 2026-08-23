def integrate_publish_execution(*,publish_execution_record_id,execution_state,external_resource_id=None):
    return {"publish_execution_record_id":publish_execution_record_id,"execution_state":str(execution_state or "UNKNOWN").upper(),"external_resource_id":external_resource_id,"read_only":True}
