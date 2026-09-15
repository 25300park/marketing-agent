from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","credential_value","credential_secret","credentials","secret","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"AUTO_LIVE_ENABLEMENT","LIVE_EXTERNAL_PUBLISH_BY_DEFAULT","CREDENTIAL_VALUE_PERSISTENCE","SECRET_LOGGING","CREATE_PUBLISHER_ENGINE","CREATE_QUEUE","CREATE_DELIVERY_ENGINE","QA_BYPASS","CEO_BYPASS","PUBLISHER_BYPASS","HUMAN_AUTHORIZATION_BYPASS","CHANGE_PROVIDER","CHANGE_MODEL","CHANGE_BUDGET","MUTATE_PHASE11_SOURCE"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c):return True
    elif isinstance(v,(list,tuple)): return any(_scan(x) for x in v)
    return False
def evaluate_live_connector_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_live_connector_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
