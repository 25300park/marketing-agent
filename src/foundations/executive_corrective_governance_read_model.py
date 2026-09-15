from copy import deepcopy
def build_corrective_governance_read_model(items,filters=None):
    filters=deepcopy(filters or {}); out=[]
    for item in deepcopy(items or []):
        if all(str(item.get(k))==str(v) for k,v in filters.items()): out.append(item)
    out.sort(key=lambda x:(-float(x.get("confidence") or 0),str(x.get("record_id",""))))
    return {"items":out,"summary":{"total_records":len(out),"closure_ready_records":sum(1 for x in out if x.get("closure_state")=="CLOSURE_READY"),"blocked_records":sum(1 for x in out if x.get("closure_state")=="BLOCKED")}}
