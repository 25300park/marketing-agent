PRIORITY_VERSION = "EXECUTIVE_PORTFOLIO_PRIORITY/v1"
RISK_PENALTY={"LOW":0.0,"MEDIUM":0.5,"HIGH":1.0,"CRITICAL":2.0,"UNKNOWN":1.5}

def prioritize_portfolio(items):
    out=[]
    for x in items or []:
        confidence=float(x.get("confidence") or 0)
        alignment=float(x.get("alignment_score") or 0)
        impact=float(x.get("impact_score") or 0)
        penalty=RISK_PENALTY.get(str(x.get("risk_level","UNKNOWN")).upper(),1.5)
        score=round(impact+alignment+confidence-penalty,6)
        out.append({**x,"portfolio_score":score})
    out.sort(key=lambda x:(-x["portfolio_score"],str(x.get("item_id",""))))
    for i,x in enumerate(out,1): x["rank"]=i
    return out
