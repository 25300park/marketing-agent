CONFIDENCE_VERSION = "EXECUTIVE_CORRECTIVE_DECISION_CONFIDENCE/v1"

def calculate_corrective_decision_confidence(*, evidence_quality, lineage_status, candidate_coverage):
    if str(lineage_status or "UNKNOWN").upper()!="VALID":
        return 0.0
    eq={"HIGH":.95,"MEDIUM":.75,"LOW":.50,"UNKNOWN":0.0}.get(str(evidence_quality).upper(),0.0)
    coverage=max(0.0,min(1.0,float(candidate_coverage or 0)))
    return round(eq*coverage,6)
