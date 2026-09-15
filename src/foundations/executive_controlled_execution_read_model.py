from copy import deepcopy
def build_controlled_execution_read_model(data):
    rows=deepcopy((data or {}).get("executions",[]))
    return {"executions":rows,"summary":{"total":len(rows),"succeeded":sum(1 for x in rows if str(x.get("execution_state") or "").upper()=="SUCCEEDED"),"failed":sum(1 for x in rows if str(x.get("execution_state") or "").upper()=="FAILED"),"partial":sum(1 for x in rows if str(x.get("execution_state") or "").upper()=="PARTIAL")},"mode":"CONTROLLED_EXECUTION"}
