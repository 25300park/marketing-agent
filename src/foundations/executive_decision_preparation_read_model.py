from copy import deepcopy
READ_MODEL_VERSION="EXECUTIVE_DECISION_PREPARATION_READ_MODEL/v1"

def build_decision_preparation_read_model(items,filters=None):
    filters=deepcopy(filters or {}); out=[]
    for item in deepcopy(items or []):
        if all(str(item.get(k))==str(v) for k,v in filters.items()):
            out.append(item)
    out.sort(key=lambda x:(-float(x.get("confidence") or 0),str(x.get("validation_id",""))))
    return {"items":out,"summary":{"total_preparations":len(out),"ready_preparations":sum(1 for x in out if x.get("readiness")=="READY"),"blocked_preparations":sum(1 for x in out if x.get("readiness")=="BLOCKED")}}
