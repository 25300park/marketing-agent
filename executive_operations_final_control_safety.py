from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","credential","credentials","secret","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"EXECUTE_ACTION","AUTHORIZE_ACTION","RECOVER_ACTION","AUTO_DECIDE","AUTO_AUTHORIZE","AUTO_EXECUTE","AUTO_RECOVER","AUTO_CLOSE","CHANGE_BUDGET","CHANGE_POLICY","CHANGE_PROVIDER","PUBLISH_EXTERNAL_CONTENT","SEND_EXTERNAL_MESSAGE","CHANGE_SECRET"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return str(k).lower()
            h=_scan(c)
            if h:return h
    elif isinstance(v,(list,tuple)):
        for c in v:
            h=_scan(c)
            if h:return h
def evaluate_final_control_payload_safety(payload):
    return {"safety_status":"BLOCKED"} if _scan(deepcopy(payload)) else {"safety_status":"SAFE"}
def evaluate_final_control_authority(authorities):
    if authorities is None:return {"authority_status":"UNKNOWN"}
    n={str(x).upper() for x in authorities}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
