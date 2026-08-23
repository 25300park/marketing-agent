from copy import deepcopy
READ_MODEL_VERSION="EXECUTIVE_DECISION_READ_MODEL/v1"
def build_decision_read_model(items,filters=None):
    filters=deepcopy(filters or {}); out=[]
    for item in deepcopy(items or []):
        if all(str(item.get(k))==str(v) for k,v in filters.items()): out.append(item)
    out.sort(key=lambda x:(str(x.get("priority","")),str(x.get("recommendation_id","")),str(x.get("snapshot_id",""))))
    return {"items":out,"summary":{"total":len(out),"blocked":sum(1 for x in out if x.get("readiness")=="BLOCKED"),"ready":sum(1 for x in out if x.get("readiness")=="READY"),"high_priority":sum(1 for x in out if x.get("priority") in ("HIGH","CRITICAL"))}}
