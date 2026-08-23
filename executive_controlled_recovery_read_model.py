from copy import deepcopy
def build_controlled_recovery_read_model(data):
    rows=deepcopy((data or {}).get("recoveries",[]))
    return {"recoveries":rows,"summary":{"total":len(rows),"succeeded":sum(1 for x in rows if str(x.get("recovery_state") or "").upper()=="SUCCEEDED"),"failed":sum(1 for x in rows if str(x.get("recovery_state") or "").upper()=="FAILED"),"partial":sum(1 for x in rows if str(x.get("recovery_state") or "").upper()=="PARTIAL")},"mode":"CONTROLLED_RECOVERY_EXECUTION"}
