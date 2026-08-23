ALTERNATIVE_VERSION = "EXECUTIVE_CORRECTIVE_DECISION_ALTERNATIVES/v1"

def compare_corrective_alternatives(actions):
    out=[]
    for item in actions or []:
        benefit=float(item.get("benefit") or 0)
        risk=float(item.get("risk") or 0)
        confidence=float(item.get("confidence") or 0)
        score=round(benefit-risk,6)
        out.append({**item,"decision_score":score,"confidence":confidence})
    out.sort(key=lambda x:(-x["decision_score"],-x["confidence"],str(x.get("action_id",""))))
    for i,item in enumerate(out,1):
        item["rank"]=i
    return out
