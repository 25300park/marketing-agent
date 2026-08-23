from copy import deepcopy
def build_execution_verification_read_model(data):
    rows=deepcopy((data or {}).get("verifications",[]))
    return {"verifications":rows,"summary":{"total":len(rows),"verified":sum(1 for x in rows if str(x.get("verification_state") or "").upper()=="VERIFIED"),"mismatch":sum(1 for x in rows if str(x.get("verification_state") or "").upper()=="MISMATCH")},"mode":"VERIFICATION_RECONCILIATION_ONLY","auto_retry_performed":False,"auto_rollback_performed":False,"auto_corrective_action_performed":False}
