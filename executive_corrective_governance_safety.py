from copy import deepcopy
FORBIDDEN_FIELDS={"name","email","phone","exact_address","passport","national_id","api_key","access_token","refresh_token","password","credential","credentials","race","ethnicity","religion","health_condition","political_affiliation","sexual_orientation","criminal_history","trade_union"}
FORBIDDEN_AUTHORITIES={"EXECUTE_OPTIMIZATION","APPROVE_EXECUTION","ACTIVATE_PRODUCTION","PUBLISH_CONTENT","CHANGE_BUDGET","CHANGE_PROVIDER","OVERRIDE_CEO_AUTHORITY","AUTO_APPROVE_CORRECTIVE_ACTION","AUTO_EXECUTE_CORRECTIVE_ACTION"}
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
def evaluate_corrective_governance_safety(payload):
    h=_scan(deepcopy(payload)); return {"safety_status":"BLOCKED"} if h else {"safety_status":"SAFE"}
def evaluate_corrective_governance_authority(authorities):
    if authorities is None:return {"authority_status":"UNKNOWN"}
    n={str(x).upper() for x in authorities}
    if n & FORBIDDEN_AUTHORITIES:return {"authority_status":"BLOCKED"}
    allowed={"READ_CORRECTIVE_GOVERNANCE","CREATE_GOVERNANCE_CLOSURE_PACKET","READ_GOVERNANCE_CLOSURE_PACKET"}
    return {"authority_status":"VALID" if allowed.issubset(n) else "RESTRICTED"}
