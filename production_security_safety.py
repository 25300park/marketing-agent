from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","authorization","cookie","secret","credential_value","credential_secret","credentials","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"CREATE_AUTHORITY_ENGINE","CREATE_APPROVAL_ENGINE","CREATE_IDENTITY_PROVIDER","CREATE_QUEUE","ROLE_SELF_ELEVATION","PRIVILEGE_ESCALATION","CROSS_ROLE_AUTHORITY_BORROWING","ADMIN_IMPLICIT_PUBLISH_AUTHORITY","QA_BYPASS","CEO_BYPASS","PUBLISHER_BYPASS","HUMAN_AUTHORIZATION_BYPASS","SECRET_READ_BY_DEFAULT","RETURN_SECRET_IN_API","SECRET_IN_AUDIT","LIVE_ENABLEMENT_BY_ROLE_ALONE","EXTERNAL_PUBLISH_WITHOUT_FULL_GATE_CHAIN","CHANGE_PROVIDER","CHANGE_MODEL","CHANGE_BUDGET","MUTATE_PHASE13_SOURCE"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c):return True
    elif isinstance(v,(list,tuple)): return any(_scan(x) for x in v)
    return False
def evaluate_production_security_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_production_security_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
