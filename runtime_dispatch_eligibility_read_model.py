from copy import deepcopy
def build_dispatch_eligibility_read_model(rows):
    data=deepcopy(rows or [])
    return {"decisions":data,"summary":{"total":len(data),"eligible":sum(1 for x in data if str(x.get("eligibility_state") or "").upper()=="ELIGIBLE"),"blocked":sum(1 for x in data if str(x.get("eligibility_state") or "").upper() in ("BLOCKED","STALE","CONFLICT"))},"mode":"READ_ONLY_ELIGIBILITY","dispatch_performed":False}
