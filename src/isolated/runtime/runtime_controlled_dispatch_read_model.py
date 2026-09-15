from copy import deepcopy
def build_controlled_dispatch_read_model(rows):
    data=deepcopy(rows or [])
    return {"dispatches":data,"summary":{"total":len(data),"running":sum(1 for x in data if str(x.get("dispatch_state") or "").upper()=="RUNNING")},"mode":"CONTROLLED_DISPATCH_READ_MODEL"}
