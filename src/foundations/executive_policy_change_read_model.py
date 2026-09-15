from copy import deepcopy
READ_MODEL_VERSION="EXECUTIVE_POLICY_CHANGE_READ_MODEL/v1"

def build_policy_change_read_model(items,filters=None):
    filters=deepcopy(filters or {}); out=[]
    for item in deepcopy(items or []):
        if all(str(item.get(k))==str(v) for k,v in filters.items()): out.append(item)
    out.sort(key=lambda x:(str(x.get("readiness","")),str(x.get("proposal_id","")),str(x.get("snapshot_id",""))))
    return {"items":out,"summary":{"total_changes":len(out),"ready_changes":sum(1 for x in out if x.get("readiness")=="READY"),"blocked_changes":sum(1 for x in out if x.get("readiness")=="BLOCKED")}}
