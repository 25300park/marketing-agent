from copy import deepcopy
def build_recovery_governance_read_model(data):
    rows=deepcopy((data or {}).get("cases",[]))
    return {"cases":rows,"summary":{"total":len(rows),"under_review":sum(1 for x in rows if str(x.get("case_state") or "").upper()=="UNDER_REVIEW"),"recovery_required":sum(1 for x in rows if str(x.get("case_state") or "").upper()=="RECOVERY_REQUIRED")},"mode":"RECOVERY_GOVERNANCE_ONLY","auto_retry_performed":False,"auto_rollback_performed":False,"auto_recovery_performed":False}
