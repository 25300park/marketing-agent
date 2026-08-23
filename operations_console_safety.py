from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","authorization","cookie","secret","credential_value","credential_secret","credentials","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"CREATE_BUSINESS_STATE","CREATE_WORKFLOW_ENGINE","CREATE_QUEUE","CREATE_APPROVAL_ENGINE","CREATE_SECURITY_ENGINE","DIRECT_DB_MUTATION","DIRECT_STATE_MUTATION","QA_BYPASS","CEO_BYPASS","PUBLISHER_BYPASS","HUMAN_AUTHORIZATION_BYPASS","DIRECT_EXTERNAL_PUBLISH","DIRECT_RECOVERY_EXECUTION","SECRET_VALUE_DISPLAY","SECRET_VALUE_API_RESPONSE","SECRET_VALUE_LOGGING","ROLE_SELF_ELEVATION","ADMIN_IMPLICIT_AUTHORITY","CHANGE_PROVIDER","CHANGE_MODEL","CHANGE_BUDGET","MUTATE_PHASE15_SOURCE"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c):return True
    elif isinstance(v,(list,tuple)): return any(_scan(x) for x in v)
    return False
def evaluate_console_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_console_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
