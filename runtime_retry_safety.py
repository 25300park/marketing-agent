from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","credential","credentials","secret","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"AUTO_RETRY","RETRY_DISPATCH","AUTO_RECOVERY","CREATE_RETRY_ENGINE","CREATE_QUEUE","MUTATE_RESULT","MUTATE_EXECUTION_CONTEXT","MUTATE_LINEAGE","BYPASS_AUTHORIZATION","BYPASS_IDEMPOTENCY","BYPASS_ATTEMPT_LIMIT","BYPASS_BACKOFF","APPROVE_GATE","BYPASS_GATE","SEND_EXTERNAL_MESSAGE","PUBLISH_EXTERNAL","CHANGE_BUDGET","CHANGE_PROVIDER","CHANGE_MODEL","CHANGE_SECRET"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c): return True
    elif isinstance(v,(list,tuple)):
        return any(_scan(x) for x in v)
    return False
def evaluate_retry_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_retry_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
