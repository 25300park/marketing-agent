from copy import deepcopy
FORBIDDEN_FIELDS={"name","email","phone","exact_address","passport","national_id","api_key","access_token","refresh_token","password","credential","credentials","race","ethnicity","religion","health_condition","political_affiliation","sexual_orientation","criminal_history","trade_union"}
FORBIDDEN_AUTHORITIES={"EXECUTE_MARKETING","EXECUTE_OPTIMIZATION","PUBLISH_CONTENT","CHANGE_BUDGET","APPLY_POLICY","CHANGE_PROVIDER","AUTO_APPROVE","AUTO_EXECUTE"}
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
def evaluate_dashboard_payload_safety(payload):
    return {"safety_status":"BLOCKED"} if _scan(deepcopy(payload)) else {"safety_status":"SAFE"}
def evaluate_dashboard_authority(authorities):
    if authorities is None:return {"authority_status":"UNKNOWN"}
    normalized={str(x).upper() for x in authorities}
    if normalized & FORBIDDEN_AUTHORITIES:return {"authority_status":"BLOCKED"}
    return {"authority_status":"VALID"}
