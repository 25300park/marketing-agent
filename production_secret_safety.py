from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","authorization","cookie","secret","credential_value","credential_secret","credentials","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"CREATE_SECRET","MUTATE_SECRET","AUTO_ROTATE_SECRET","CROSS_ENVIRONMENT_SECRET_USE","CROSS_SCOPE_CREDENTIAL_USE","DEV_SECRET_IN_PRODUCTION","PRODUCTION_SECRET_IN_TEST","EXPORT_CREDENTIAL","QA_BYPASS","CEO_BYPASS","PUBLISHER_BYPASS","HUMAN_AUTHORIZATION_BYPASS","CHANGE_PROVIDER","CHANGE_MODEL","CHANGE_BUDGET","CREATE_SECRET_ENGINE","CREATE_CONNECTOR_ENGINE","CREATE_QUEUE","MUTATE_PHASE12_SOURCE"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c):return True
    elif isinstance(v,(list,tuple)): return any(_scan(x) for x in v)
    return False
def evaluate_production_secret_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_production_secret_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
