from copy import deepcopy
READ_MODEL_VERSION="EXECUTIVE_GOVERNANCE_KNOWLEDGE_READ_MODEL/v1"

def build_governance_knowledge_read_model(items,filters=None):
    filters=deepcopy(filters or {}); out=[]
    for item in deepcopy(items or []):
        if all(str(item.get(k))==str(v) for k,v in filters.items()): out.append(item)
    out.sort(key=lambda x:(int(x.get("rank",999999)),str(x.get("knowledge_id",""))))
    return {"items":out,"summary":{"total_matches":len(out),"applicable":sum(1 for x in out if x.get("applicability")=="APPLICABLE"),"conflicted":sum(1 for x in out if x.get("conflict_state")=="CONFLICT")}}
