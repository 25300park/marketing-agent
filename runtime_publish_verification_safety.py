from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","credential_secret","credentials","secret","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"AUTO_FIX","AUTO_EDIT","AUTO_DELETE","AUTO_REPUBLISH","AUTO_RETRY","AUTO_RECOVERY","EXTERNAL_RESOURCE_RETARGETING","MUTATE_PAYLOAD","TARGET_RETARGETING","CHANNEL_RETARGETING","AUTHORIZATION_OVERRIDE","MUTATE_EXECUTION_RECORD","CREATE_VERIFICATION_ENGINE","CREATE_CONNECTOR_ENGINE","PERSIST_SECRET_MATERIAL","MUTATE_SECRET","QA_OVERRIDE","CEO_OVERRIDE","PUBLISHER_GATE_OVERRIDE","PREPARATION_OVERRIDE","MUTATE_RESULT","MUTATE_EXECUTION_CONTEXT","MUTATE_LINEAGE"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c):return True
    elif isinstance(v,(list,tuple)): return any(_scan(x) for x in v)
    return False
def evaluate_publish_verification_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_publish_verification_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
