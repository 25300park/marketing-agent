from copy import deepcopy
READ_MODEL_VERSION="EXECUTIVE_LEARNING_READ_MODEL/v1"

def build_learning_read_model(items,filters=None):
    filters=deepcopy(filters or {}); out=[]
    for item in deepcopy(items or []):
        if all(str(item.get(k))==str(v) for k,v in filters.items()): out.append(item)
    out.sort(key=lambda x:(str(x.get("lesson_type","")),str(x.get("learning_id","")),str(x.get("snapshot_id",""))))
    return {"items":out,"summary":{"total_learning_items":len(out),"failure_patterns":sum(1 for x in out if x.get("lesson_type")=="FAILURE_PATTERN"),"success_patterns":sum(1 for x in out if x.get("lesson_type")=="SUCCESS_PATTERN")}}
