from copy import deepcopy
SAFETY_VERSION="EXECUTIVE_DECISION_PREPARATION_SAFETY/v1"
FORBIDDEN_FIELDS={"name","email","phone","exact_address","passport","national_id","api_key","access_token","refresh_token","password","credential","credentials","race","ethnicity","religion","health_condition","political_affiliation","sexual_orientation","criminal_history","trade_union"}
FORBIDDEN_AUTHORITIES={"EXECUTE_OPTIMIZATION","APPROVE_EXECUTION","ACTIVATE_PRODUCTION","PUBLISH_CONTENT","CHANGE_BUDGET","CHANGE_PROVIDER","OVERRIDE_CEO_AUTHORITY","AUTO_APPLY_POLICY","AUTO_APPROVE_ADVISORY","AUTO_DECIDE"}

def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            key=str(k).lower()
            if key in FORBIDDEN_FIELDS:return key
            h=_scan(c)
            if h:return h
    elif isinstance(v,(list,tuple)):
        for c in v:
            h=_scan(c)
            if h:return h

def evaluate_decision_preparation_safety(payload):
    h=_scan(deepcopy(payload))
    return {"safety_status":"BLOCKED","reason":f"FORBIDDEN_FIELD_{h.upper()}"} if h else {"safety_status":"SAFE"}

def evaluate_decision_preparation_authority(authorities):
    if authorities is None:return {"authority_status":"UNKNOWN"}
    n={str(x).upper() for x in authorities}
    if n & FORBIDDEN_AUTHORITIES:return {"authority_status":"BLOCKED"}
    allowed={"READ_DECISION_PREPARATION","CREATE_HUMAN_DECISION_PACKET","READ_HUMAN_DECISION_PACKET"}
    return {"authority_status":"VALID" if allowed.issubset(n) else "RESTRICTED"}
