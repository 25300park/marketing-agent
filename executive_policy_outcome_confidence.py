CONFIDENCE_VERSION = "EXECUTIVE_POLICY_OUTCOME_CONFIDENCE/v1"

def calculate_policy_outcome_confidence(*, evidence_quality, evidence_state, validation_completion):
    if evidence_state in ("BROKEN","UNKNOWN"):
        return 0.0
    eq={"HIGH":.95,"MEDIUM":.75,"LOW":.50,"UNKNOWN":0.0}.get(str(evidence_quality).upper(),0.0)
    completion=max(0.0,min(1.0,float(validation_completion or 0)))
    score=(eq+completion)/2
    if evidence_state=="DEGRADED":
        score*=.8
    return round(score,6)
