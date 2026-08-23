from copy import deepcopy
READ_MODEL_VERSION="EXECUTIVE_PORTFOLIO_READ_MODEL/v1"

def build_portfolio_read_model(items,filters=None):
    filters=deepcopy(filters or {}); out=[]
    for item in deepcopy(items or []):
        if all(str(item.get(k))==str(v) for k,v in filters.items()): out.append(item)
    out.sort(key=lambda x:(int(x.get("rank",999999)),str(x.get("item_id",""))))
    return {"items":out,"summary":{"total_items":len(out),"ready_items":sum(1 for x in out if x.get("readiness")=="READY"),"blocked_items":sum(1 for x in out if x.get("readiness")=="BLOCKED")}}
