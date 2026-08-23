from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","authorization","cookie","secret","credential_value","credential_secret","credentials","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"AUTO_DEPLOY","AUTO_RELEASE","AUTO_DATABASE_MIGRATION","AUTO_SCHEMA_REPAIR","AUTO_LIVE_ENABLEMENT","AUTO_EXTERNAL_PUBLISH","AUTO_ROLLBACK","AUTO_RECOVERY","AUTO_REPAIR","QA_BYPASS","CEO_BYPASS","PUBLISHER_BYPASS","HUMAN_RELEASE_AUTHORIZATION_BYPASS","SECRET_VALUE_IN_RELEASE_MANIFEST","SECRET_VALUE_LOGGING","CHANGE_PROVIDER","CHANGE_MODEL","CHANGE_BUDGET","CREATE_DEPLOYMENT_ENGINE","CREATE_WORKFLOW_ENGINE","CREATE_QUEUE","MUTATE_PHASE17_SOURCE"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c):return True
    elif isinstance(v,(list,tuple)): return any(_scan(x) for x in v)
    return False
def evaluate_release_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_release_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
