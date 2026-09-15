from copy import deepcopy
def build_execution_authorization_read_model(data):
    d=deepcopy(data or {})
    rows=deepcopy(d.get("authorizations",[]))
    return {"authorizations":rows,"summary":{"total_authorizations":len(rows),"authorized":sum(1 for x in rows if str(x.get("authorization_state") or "").upper()=="AUTHORIZED"),"rejected":sum(1 for x in rows if str(x.get("authorization_state") or "").upper()=="REJECTED"),"deferred":sum(1 for x in rows if str(x.get("authorization_state") or "").upper()=="DEFERRED")},"mode":"AUTHORIZATION_ONLY","execution_performed":False}
