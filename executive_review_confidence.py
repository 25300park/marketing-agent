CONFIDENCE_VERSION = "EXECUTIVE_REVIEW_CONFIDENCE/v1"

def calculate_review_confidence(*, evidence_quality, freshness, lineage_status, observation_completeness):
    if lineage_status != "VALID" or freshness == "UNKNOWN":
        return 0.0
    base={"HIGH":.95,"MEDIUM":.75,"LOW":.50,"UNKNOWN":0.0}.get(str(evidence_quality).upper(),0.0)
    completeness=max(0.0,min(1.0,float(observation_completeness or 0)))
    score=(base+completeness)/2
    if freshness=="STALE": score*=.8
    elif freshness=="EXPIRED": score*=.4
    return round(score,6)
