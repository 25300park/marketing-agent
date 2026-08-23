from copy import deepcopy
READ_MODEL_VERSION="EXECUTIVE_POLICY_ARCHIVE_READ_MODEL/v1"

def build_archive_read_model(items,filters=None):
    filters=deepcopy(filters or {}); out=[]
    for item in deepcopy(items or []):
        if all(str(item.get(k))==str(v) for k,v in filters.items()): out.append(item)
    out.sort(key=lambda x:(str(x.get("lifecycle_state","")),str(x.get("policy_id","")),str(x.get("version",""))))
    return {"items":out,"summary":{"total_archived":len(out),"retired":sum(1 for x in out if x.get("lifecycle_state")=="RETIRED"),"superseded":sum(1 for x in out if x.get("lifecycle_state")=="SUPERSEDED")}}
