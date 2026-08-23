RECOMMENDATION_EFFECTIVENESS_VERSION = "EXECUTIVE_RECOMMENDATION_EFFECTIVENESS/v1"

def evaluate_recommendation_effectiveness(*, recommendation_priority, decision_effectiveness):
    priority = str(recommendation_priority or "UNKNOWN").upper()
    eff = str(decision_effectiveness or "UNKNOWN").upper()
    if eff == "UNKNOWN":
        return {"status":"UNKNOWN","learning_weight":0.0}
    base = {"CRITICAL":1.0,"HIGH":0.9,"MEDIUM":0.7,"LOW":0.5}.get(priority,0.4)
    factor = {"EFFECTIVE":1.0,"PARTIAL":0.6,"INEFFECTIVE":-1.0}.get(eff,0.0)
    return {"status":eff,"learning_weight":round(base*factor,6)}
