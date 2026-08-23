from copy import deepcopy
def aggregate_execution_verifications(items):
    rows=[deepcopy(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("verification_id","")))
    return {"verifications":rows,"summary":{"total":len(rows),"verified":sum(1 for x in rows if str(x.get("verification_state") or "").upper()=="VERIFIED"),"mismatch":sum(1 for x in rows if str(x.get("verification_state") or "").upper()=="MISMATCH")}}
