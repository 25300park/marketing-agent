from copy import deepcopy
FORBIDDEN_FIELDS={"name","email","phone","exact_address","passport","national_id","api_key","access_token","refresh_token","password","credential","credentials","race","ethnicity","religion","health_condition","political_affiliation","sexual_orientation","criminal_history","trade_union"}
FORBIDDEN_AUTHORITIES={"EXECUTE_MARKETING","EXECUTE_OPTIMIZATION","PUBLISH_CONTENT","CHANGE_BUDGET","APPLY_POLICY","CHANGE_PROVIDER","AUTO_APPROVE","AUTO_EXECUTE","AUTO_SELECT_OPTION","GENERATE_DECISION","RECLASSIFY_READINESS","CHANGE_CONFIDENCE","RECALCULATE_RISK"}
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
def evaluate_decision_prep_payload_safety(payload):
    return {"safety_status":"BLOCKED"} if _scan(deepcopy(payload)) else {"safety_status":"SAFE"}
def evaluate_decision_prep_authority(authorities):
    if authorities is None:return {"authority_status":"UNKNOWN"}
    n={str(x).upper() for x in authorities}
    if n & FORBIDDEN_AUTHORITIES:return {"authority_status":"BLOCKED"}
    return {"authority_status":"VALID"}
