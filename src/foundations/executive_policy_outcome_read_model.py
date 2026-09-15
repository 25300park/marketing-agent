from copy import deepcopy
READ_MODEL_VERSION="EXECUTIVE_POLICY_OUTCOME_READ_MODEL/v1"

def build_policy_outcome_read_model(items,filters=None):
    filters=deepcopy(filters or {}); out=[]
    for item in deepcopy(items or []):
        if all(str(item.get(k))==str(v) for k,v in filters.items()): out.append(item)
    out.sort(key=lambda x:(str(x.get("closure_state","")),str(x.get("proposal_id","")),str(x.get("snapshot_id",""))))
    return {"items":out,"summary":{"total_outcomes":len(out),"ready_to_close":sum(1 for x in out if x.get("closure_state")=="READY_TO_CLOSE"),"review_required":sum(1 for x in out if x.get("closure_state")=="REVIEW_REQUIRED")}}
