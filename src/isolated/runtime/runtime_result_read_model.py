from copy import deepcopy
def build_runtime_result_read_model(rows):
    data=deepcopy(rows or [])
    return {"results":data,"summary":{"total":len(data),"succeeded":sum(1 for x in data if str(x.get("result_state") or "").upper()=="SUCCEEDED"),"failed":sum(1 for x in data if str(x.get("result_state") or "").upper() in ("FAILED","REJECTED","TIMED_OUT"))},"mode":"READ_ONLY_RUNTIME_RESULT"}
