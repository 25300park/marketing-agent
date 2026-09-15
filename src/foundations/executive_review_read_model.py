from copy import deepcopy
READ_MODEL_VERSION="EXECUTIVE_REVIEW_READ_MODEL/v1"

def build_review_read_model(items,filters=None):
    filters=deepcopy(filters or {}); out=[]
    for item in deepcopy(items or []):
        if all(str(item.get(k))==str(v) for k,v in filters.items()): out.append(item)
    out.sort(key=lambda x:(str(x.get("review_state","")),str(x.get("decision_id","")),str(x.get("snapshot_id",""))))
    return {"items":out,"summary":{"total_reviews":len(out),"ready_reviews":sum(1 for x in out if x.get("review_state")=="READY"),"off_track_reviews":sum(1 for x in out if x.get("outcome_state") in ("OFF_TRACK","FAILED"))}}
