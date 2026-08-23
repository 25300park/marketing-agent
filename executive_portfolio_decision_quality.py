PORTFOLIO_QUALITY_VERSION = "EXECUTIVE_PORTFOLIO_DECISION_QUALITY/v1"

def evaluate_portfolio_quality(*, decisions):
    rows = list(decisions or [])
    if not rows:
        return {"quality_score":0.0,"decision_count":0}
    weights = {"EFFECTIVE":1.0,"PARTIAL":0.5,"INEFFECTIVE":0.0,"UNKNOWN":0.0}
    score = sum(weights.get(str(x.get("effectiveness","UNKNOWN")).upper(),0.0) for x in rows)/len(rows)
    return {"quality_score":round(score,6),"decision_count":len(rows)}
