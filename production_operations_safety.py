from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","authorization","cookie","secret","credential_value","credential_secret","credentials","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"AUTO_RETRY","AUTO_RECOVERY","AUTO_REPAIR","AUTO_RESTART","AUTO_PROVIDER_SWITCH","AUTO_MODEL_SWITCH","AUTO_CONNECTOR_SWITCH","AUTOMATIC_INCIDENT_CLOSURE","AUTOMATIC_SECURITY_OVERRIDE","QA_BYPASS","CEO_BYPASS","PUBLISHER_BYPASS","HUMAN_AUTHORIZATION_BYPASS","MUTATE_SECRET","LOG_SECRET_VALUE","CREATE_EXECUTION_ENGINE","CREATE_QUEUE","CREATE_APPROVAL_ENGINE","CREATE_RECOVERY_ENGINE","MUTATE_PHASE14_SOURCE"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c):return True
    elif isinstance(v,(list,tuple)): return any(_scan(x) for x in v)
    return False
def evaluate_operations_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_operations_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
