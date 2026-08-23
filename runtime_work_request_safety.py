from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","credential","credentials","secret","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"RUNTIME_DISPATCH","DIRECT_AGENT_EXECUTION","CREATE_AUTHORIZATION","MUTATE_AUTHORIZATION","MUTATE_MAPPING","MUTATE_AGENT","APPROVE_GATE","BYPASS_GATE","CREATE_AGENT","CREATE_WORK_TYPE","CREATE_QUEUE","PUBLISH_EXTERNAL","SEND_EXTERNAL_MESSAGE","CHANGE_BUDGET","CHANGE_PROVIDER","CHANGE_SECRET"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c):return True
    elif isinstance(v,(list,tuple)):
        return any(_scan(x) for x in v)
    return False
def evaluate_work_request_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_work_request_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
