from copy import deepcopy
def build_runtime_work_request_read_model(rows):
    data=deepcopy(rows or [])
    return {"requests":data,"summary":{"total":len(data),"ready":sum(1 for x in data if str(x.get("request_state") or "").upper()=="READY")},"mode":"READ_ONLY_WORK_REQUEST","dispatch_performed":False}
