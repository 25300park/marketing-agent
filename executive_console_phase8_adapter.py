from copy import deepcopy
def adapt_phase8_read_models(read_models):
    d=deepcopy(read_models or {})
    return {"source_phase":"PHASE8","kpi":deepcopy(d.get("kpi",{})),"advisory":deepcopy(d.get("advisory",{})),"governance":deepcopy(d.get("governance",{})),"read_only":True}
