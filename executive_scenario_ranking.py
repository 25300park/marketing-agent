RANKING_VERSION = "EXECUTIVE_SCENARIO_RANKING/v1"
RISK_PENALTY = {"LOW":0,"MEDIUM":1,"HIGH":2,"CRITICAL":4,"UNKNOWN":3}

def rank_options(options):
    scored=[]
    for x in options or []:
        base=float(x.get("net_impact_score",0))
        confidence=float(x.get("confidence") or 0)
        penalty=RISK_PENALTY.get(str(x.get("risk_level","UNKNOWN")).upper(),3)
        final=round(base + confidence - penalty,6)
        scored.append({**x,"ranking_score":final})
    scored.sort(key=lambda x:(-x["ranking_score"],str(x.get("option_id",""))))
    for idx,x in enumerate(scored,1):
        x["rank"]=idx
    return scored
