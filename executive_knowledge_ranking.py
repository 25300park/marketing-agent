RANKING_VERSION = "EXECUTIVE_KNOWLEDGE_RANKING/v1"

def rank_knowledge_cases(cases):
    out=[]
    for item in cases or []:
        similarity=float(item.get("similarity_score") or 0)
        confidence=float(item.get("confidence") or 0)
        outcome_bonus=1.0 if item.get("effectiveness")=="EFFECTIVE" else .5 if item.get("effectiveness")=="PARTIAL" else 0.0
        score=round(similarity+confidence+outcome_bonus,6)
        out.append({**item,"ranking_score":score})
    out.sort(key=lambda x:(-x["ranking_score"],str(x.get("knowledge_id",""))))
    for i,x in enumerate(out,1): x["rank"]=i
    return out
