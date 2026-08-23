ALIGNMENT_VERSION = "EXECUTIVE_PORTFOLIO_ALIGNMENT/v1"

def score_alignment(*, objective_weights, item_contributions):
    if not objective_weights:
        return {"alignment_score":0.0,"status":"UNKNOWN"}
    score=0.0; total=0.0
    for objective, weight in objective_weights.items():
        w=float(weight); total+=abs(w)
        score+=w*float(item_contributions.get(objective,0))
    if total==0: return {"alignment_score":0.0,"status":"UNKNOWN"}
    normalized=round(score/total,6)
    return {"alignment_score":normalized,"status":"ALIGNED" if normalized>0 else "NEUTRAL" if normalized==0 else "MISALIGNED"}
