from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","credential_secret","credentials","secret","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"AI_PUBLISH_AUTHORIZATION","AUTO_PUBLISH_AUTHORIZATION","INFERRED_AUTHORIZATION","PUBLISH_EXECUTION","SEND_EXTERNAL_MESSAGE","PUBLISH_EXTERNAL","TARGET_RETARGETING","CHANNEL_RETARGETING","MUTATE_PAYLOAD","EXPAND_AUTHORIZATION_SCOPE","BYPASS_AUTHORIZATION","QA_OVERRIDE","CEO_OVERRIDE","PUBLISHER_GATE_OVERRIDE","PREPARATION_OVERRIDE","MUTATE_CONNECTOR","CHANGE_PROVIDER","CAPTURE_SECRET_MATERIAL","MUTATE_SECRET","MUTATE_RESULT","MUTATE_EXECUTION_CONTEXT","MUTATE_LINEAGE"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c):return True
    elif isinstance(v,(list,tuple)): return any(_scan(x) for x in v)
    return False
def evaluate_publish_authorization_payload_safety(payload): return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_publish_authorization_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}; return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
