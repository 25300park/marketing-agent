from copy import deepcopy
def build_agent_registry_read_model(rows):
    data=deepcopy(rows or [])
    return {"agents":data,"summary":{"total":len(data),"available":sum(1 for x in data if str(x.get("availability_state") or "").upper()=="AVAILABLE")},"mode":"READ_ONLY_ADAPTER","new_registry_created":False}
