def build_kpi_exception_view(*,metric_id,exception_state,message):
    return {"metric_id":str(metric_id),"exception_state":str(exception_state or "UNKNOWN").upper(),"message":str(message),"read_only":True}
