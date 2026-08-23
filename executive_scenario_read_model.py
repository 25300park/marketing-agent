from copy import deepcopy
READ_MODEL_VERSION="EXECUTIVE_SCENARIO_READ_MODEL/v1"

def build_scenario_read_model(items,filters=None):
    filters=deepcopy(filters or {})
    out=[]
    for item in deepcopy(items or []):
        if all(str(item.get(k))==str(v) for k,v in filters.items()):
            out.append(item)
    out.sort(key=lambda x:(int(x.get("rank",999999)),str(x.get("option_id","")),str(x.get("snapshot_id",""))))
    return {"items":out,"summary":{"total_options":len(out),"ready_options":sum(1 for x in out if x.get("readiness")=="READY"),"high_risk_options":sum(1 for x in out if x.get("risk_level") in ("HIGH","CRITICAL"))}}
