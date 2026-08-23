CONFIDENCE_VERSION = "EXECUTIVE_DECISION_REVIEW_CONFIDENCE/v1"

def calculate_review_confidence(*, evidence_quality, lineage_status, root_cause_coverage):
    if str(lineage_status or "UNKNOWN").upper()!="VALID":
        return 0.0
    eq={"HIGH":.95,"MEDIUM":.75,"LOW":.50,"UNKNOWN":0.0}.get(str(evidence_quality).upper(),0.0)
    coverage=max(0.0,min(1.0,float(root_cause_coverage or 0)))
    return round(eq*coverage,6)
