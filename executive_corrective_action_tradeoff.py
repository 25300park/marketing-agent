TRADEOFF_VERSION = "EXECUTIVE_CORRECTIVE_ACTION_TRADEOFF/v1"

def build_corrective_action_tradeoff_matrix(actions):
    out=[]
    for item in actions or []:
        benefit=float(item.get("benefit") or 0)
        risk=float(item.get("risk") or 0)
        confidence=float(item.get("confidence") or 0)
        score=round(benefit-risk,6)
        out.append({**item,"net_value":score,"confidence":confidence})
    out.sort(key=lambda x:(-x["net_value"],-x["confidence"],str(x.get("action_id",""))))
    for i,item in enumerate(out,1):
        item["rank"]=i
    return out
