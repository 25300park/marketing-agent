def build_cost_resource_view(*,cost_estimate,currency,resource_level,source_ref):
    return {"cost_estimate":cost_estimate,"currency":str(currency),"resource_level":str(resource_level).upper(),"source_ref":str(source_ref),"read_only":True}
