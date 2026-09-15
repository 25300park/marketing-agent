from copy import deepcopy
def build_recovery_closure_read_model(data):
    rows=deepcopy((data or {}).get("closures",[]))
    return {"closures":rows,"summary":{"total":len(rows),"closed":sum(1 for x in rows if str(x.get("closure_state") or "").upper()=="CLOSED"),"reopened":sum(1 for x in rows if str(x.get("closure_state") or "").upper()=="REOPENED"),"escalated":sum(1 for x in rows if str(x.get("closure_state") or "").upper()=="ESCALATED")},"mode":"RECOVERY_CLOSURE_ONLY","auto_close_performed":False,"auto_reopen_performed":False,"auto_escalation_decision":False}
