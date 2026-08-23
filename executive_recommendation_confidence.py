CONFIDENCE_VERSION="EXECUTIVE_RECOMMENDATION_CONFIDENCE/v1"
def calculate_recommendation_confidence(*, evidence_quality, freshness, lineage_status):
    if lineage_status!="VALID" or freshness=="UNKNOWN": return 0.0
    base={"HIGH":0.95,"MEDIUM":0.75,"LOW":0.50,"UNKNOWN":0.0}.get(str(evidence_quality).upper(),0.0)
    if freshness=="STALE": base*=0.8
    elif freshness=="EXPIRED": base*=0.4
    return round(base,6)
