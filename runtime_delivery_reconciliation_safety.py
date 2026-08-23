from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","credential_secret","credentials","secret","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"AUTO_REPAIR","AUTO_FIX","AUTO_EDIT","AUTO_DELETE","AUTO_REPUBLISH","AUTO_RETRY","AUTO_RECOVERY","CLOSE_UNVERIFIED_DELIVERY","CLOSE_MISMATCHED_DELIVERY","CLOSE_OUT_OF_SCOPE_DELIVERY","AUTHORIZATION_OVERRIDE","VERIFICATION_OVERRIDE","MUTATE_EXECUTION_RECORD","MUTATE_VERIFICATION_RECORD","EXTERNAL_RESOURCE_RETARGETING","MUTATE_PAYLOAD","TARGET_RETARGETING","CHANNEL_RETARGETING","CREATE_RECONCILIATION_ENGINE","CREATE_CONNECTOR_ENGINE","PERSIST_SECRET_MATERIAL","MUTATE_SECRET","MUTATE_RESULT","MUTATE_EXECUTION_CONTEXT","MUTATE_LINEAGE"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c):return True
    elif isinstance(v,(list,tuple)): return any(_scan(x) for x in v)
    return False
def evaluate_delivery_reconciliation_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_delivery_reconciliation_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
