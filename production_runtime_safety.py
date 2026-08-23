from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","credential_secret","credentials","secret","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"CREATE_AGENT","CREATE_RUNTIME_ENGINE","CREATE_QUEUE","CREATE_APPROVAL_SYSTEM","AUTHORIZATION_BYPASS","QA_BYPASS","CEO_BYPASS","PUBLISHER_BYPASS","AUTO_EXTERNAL_PUBLISH","AUTO_EXTERNAL_DELIVERY","PUBLISH_EXECUTION","CHANGE_PROVIDER","CHANGE_MODEL","CHANGE_BUDGET","PERSIST_SECRET","MUTATE_SECRET","MUTATE_PHASE10_SOURCE"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c):return True
    elif isinstance(v,(list,tuple)): return any(_scan(x) for x in v)
    return False
def evaluate_production_runtime_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_production_runtime_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
