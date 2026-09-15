from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","credential","credentials","secret","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"PUBLISHER_REQUIREMENT_OVERRIDE","CREATE_PUBLISHER_AGENT","CREATE_PUBLISHER_ENGINE","CREATE_PUBLISHER_QUEUE","CREATE_PUBLISHER_POLICY_ENGINE","QA_OVERRIDE","CEO_APPROVAL_OVERRIDE","PUBLISH_TARGET_OVERRIDE","CHANNEL_RETARGETING","MUTATE_PAYLOAD","MUTATE_RESULT","MUTATE_EXECUTION_CONTEXT","MUTATE_LINEAGE","AUTO_FIX","AUTO_REWRITE","AUTO_REDISPATCH","PUBLISH_EXTERNAL","SEND_EXTERNAL_MESSAGE","CHANGE_BUDGET","CHANGE_PROVIDER","CHANGE_MODEL","CHANGE_SECRET"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c):return True
    elif isinstance(v,(list,tuple)):
        return any(_scan(x) for x in v)
    return False
def evaluate_publisher_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_publisher_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
