def build_kpi_observation_view(*,metric_id,current_value,previous_value,observed_at,source_ref):
    return {"metric_id":str(metric_id),"current_value":current_value,"previous_value":previous_value,"observed_at":observed_at,"source_ref":str(source_ref),"read_only":True}
