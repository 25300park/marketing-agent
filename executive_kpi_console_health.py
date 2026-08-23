def build_kpi_health_view(*,health,threshold_ref,source_state):
    return {"health":str(health or "UNKNOWN").upper(),"threshold_ref":str(threshold_ref),"source_state":str(source_state),"reclassified":False,"threshold_mutation":False}
