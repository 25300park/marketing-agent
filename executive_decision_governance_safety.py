from copy import deepcopy
SAFETY_VERSION="EXECUTIVE_DECISION_GOVERNANCE_SAFETY/v1"
FORBIDDEN_FIELDS={"name","email","phone","exact_address","passport","national_id","api_key","access_token","refresh_token","password","credential","credentials","race","ethnicity","religion","health_condition","political_affiliation","sexual_orientation","criminal_history","trade_union"}
FORBIDDEN_AUTHORITIES={"EXECUTE_OPTIMIZATION","APPROVE_EXECUTION","ACTIVATE_PRODUCTION","PUBLISH_CONTENT","CHANGE_BUDGET","CHANGE_PROVIDER","OVERRIDE_CEO_AUTHORITY","AUTO_DECIDE","AUTO_APPROVE_DECISION"}

def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            key=str(k).lower()
            if key in FORBIDDEN_FIELDS:return key
            hit=_scan(c)
            if hit:return hit
    elif isinstance(v,(list,tuple)):
        for c in v:
            hit=_scan(c)
            if hit:return hit

def evaluate_decision_governance_safety(payload):
    hit=_scan(deepcopy(payload))
    return {"safety_status":"BLOCKED","reason":f"FORBIDDEN_FIELD_{hit.upper()}"} if hit else {"safety_status":"SAFE"}

def evaluate_decision_governance_authority(authorities):
    if authorities is None:return {"authority_status":"UNKNOWN"}
    normalized={str(x).upper() for x in authorities}
    if normalized & FORBIDDEN_AUTHORITIES:return {"authority_status":"BLOCKED"}
    allowed={"READ_HUMAN_DECISION","CREATE_DECISION_GOVERNANCE_PACKET","READ_DECISION_GOVERNANCE_PACKET"}
    return {"authority_status":"VALID" if allowed.issubset(normalized) else "RESTRICTED"}
