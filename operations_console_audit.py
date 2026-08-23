from copy import deepcopy
def build_audit_evidence_console(events):
    safe=[]
    forbidden={"secret","access_token","refresh_token","password","credential_value","api_key","authorization","cookie"}
    for event in events or []:
        safe.append({k:v for k,v in dict(event).items() if str(k).lower() not in forbidden})
    return {"console_state":"READY","events":deepcopy(safe),"secret_value_visible":False,"read_only":True}
