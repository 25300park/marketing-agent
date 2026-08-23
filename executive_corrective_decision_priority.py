PRIORITY_VERSION = "EXECUTIVE_CORRECTIVE_DECISION_PRIORITY/v1"

def prioritize_corrective_actions(actions):
    out=[]
    for item in actions or []:
        net=float(item.get("net_assessment") or 0)
        confidence=float(item.get("confidence") or 0)
        priority_score=round(net+confidence,6)
        out.append({**item,"priority_score":priority_score})
    out.sort(key=lambda x:(-x["priority_score"],str(x.get("action_id",""))))
    for i,item in enumerate(out,1):
        item["priority_rank"]=i
    return out
