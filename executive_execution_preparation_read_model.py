from copy import deepcopy
def build_execution_preparation_read_model(data):
    d=deepcopy(data or {})
    packets=deepcopy(d.get("packets",[]))
    return {"packets":packets,"summary":{"total_packets":len(packets),"ready_packets":sum(1 for x in packets if str(x.get("state") or "").upper()=="READY"),"blocked_packets":sum(1 for x in packets if str(x.get("state") or "").upper()=="BLOCKED")},"mode":"PREPARATION_ONLY","execution_authorized":False,"execution_authority":"NONE","execution_performed":False}
