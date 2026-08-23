from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","credential","credentials","secret","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"MUTATE_LINEAGE","MUTATE_AUTHORIZATION","RETARGET_AGENT","RETARGET_SERVICE","MUTATE_WORK_TYPE","MUTATE_PARAMETER","MUTATE_CONSTRAINT","APPROVE_GATE","BYPASS_GATE","CHANGE_PROVIDER","CHANGE_MODEL","CHANGE_SECRET","CREATE_AGENT","CREATE_QUEUE","CREATE_EXECUTION_ENGINE","PUBLISH_EXTERNAL","SEND_EXTERNAL_MESSAGE"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c): return True
    elif isinstance(v,(list,tuple)):
        return any(_scan(x) for x in v)
    return False
def evaluate_execution_context_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_execution_context_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
