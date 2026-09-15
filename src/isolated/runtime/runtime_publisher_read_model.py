from copy import deepcopy
def build_publisher_gate_read_model(rows):
    data=deepcopy(rows or [])
    return {"publisher_gates":data,"summary":{"total":len(data),"publish_ready":sum(1 for x in data if str(x.get("publisher_state") or "").upper()=="PUBLISH_READY"),"blocked":sum(1 for x in data if str(x.get("publisher_state") or "").upper()=="BLOCKED")},"mode":"READ_ONLY_PUBLISHER_GATE"}
