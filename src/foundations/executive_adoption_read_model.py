from copy import deepcopy
READ_MODEL_VERSION="EXECUTIVE_ADOPTION_READ_MODEL/v1"

def build_adoption_read_model(items,filters=None):
    filters=deepcopy(filters or {}); out=[]
    for item in deepcopy(items or []):
        if all(str(item.get(k))==str(v) for k,v in filters.items()): out.append(item)
    out.sort(key=lambda x:(str(x.get("readiness","")),str(x.get("proposal_id","")),str(x.get("snapshot_id",""))))
    return {"items":out,"summary":{"total_candidates":len(out),"ready_candidates":sum(1 for x in out if x.get("readiness")=="READY"),"blocked_candidates":sum(1 for x in out if x.get("readiness")=="BLOCKED")}}
