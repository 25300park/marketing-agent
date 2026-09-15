from copy import deepcopy
def build_connector_delivery_console(connectors):
    safe=[]
    for x in connectors or []:
        row={k:v for k,v in dict(x).items() if str(k).lower() not in {"secret","access_token","refresh_token","password","credential_value","api_key"}}
        safe.append(row)
    return {"console_state":"READY","connectors":deepcopy(safe),"secret_value_visible":False,"direct_connector_call_allowed":False}
