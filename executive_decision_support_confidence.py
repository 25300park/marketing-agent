CONFIDENCE_VERSION = "EXECUTIVE_DECISION_SUPPORT_CONFIDENCE/v1"

def calculate_decision_support_confidence(*, similarity_score, evidence_quality, applicability_state, conflict_state):
    if conflict_state=="CONFLICT" or applicability_state=="NOT_APPLICABLE":
        return 0.0
    sim=max(0.0,min(1.0,float(similarity_score or 0)))
    eq={"HIGH":.95,"MEDIUM":.75,"LOW":.50,"UNKNOWN":0.0}.get(str(evidence_quality).upper(),0.0)
    score=(sim+eq)/2
    if applicability_state=="PARTIAL":
        score*=.8
    return round(score,6)
