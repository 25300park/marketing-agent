def build_kpi_definition_view(*,metric_id,name,unit,description):
    return {"metric_id":str(metric_id),"name":str(name),"unit":str(unit),"description":str(description),"read_only":True}
