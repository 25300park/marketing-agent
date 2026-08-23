from copy import deepcopy
def build_task_mapping_read_model(rows):
    data=deepcopy(rows or [])
    return {"mappings":data,"summary":{"total":len(data),"valid":sum(1 for x in data if str(x.get("mapping_state") or "").upper()=="VALID")},"mode":"READ_ONLY_MAPPING","dispatch_performed":False}
