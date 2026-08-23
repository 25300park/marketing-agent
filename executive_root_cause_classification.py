ROOT_CAUSE_VERSION = "EXECUTIVE_ROOT_CAUSE_CLASSIFICATION/v1"

def classify_root_causes(causes):
    counts={}
    for item in causes or []:
        cause=str(item.get("cause") or "UNKNOWN").upper()
        counts[cause]=counts.get(cause,0)+1
    out=[{"cause":k,"count":v} for k,v in counts.items()]
    out.sort(key=lambda x:(-x["count"],x["cause"]))
    return out
