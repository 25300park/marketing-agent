CONFIDENCE_VERSION = "EXECUTIVE_DECISION_OUTCOME_CONFIDENCE/v1"

def calculate_outcome_confidence(*, evidence_quality, lineage_status, observation_coverage):
    if str(lineage_status).upper()!="VALID":
        return 0.0
    eq={"HIGH":.95,"MEDIUM":.75,"LOW":.50,"UNKNOWN":0.0}.get(str(evidence_quality).upper(),0.0)
    coverage=max(0.0,min(1.0,float(observation_coverage or 0)))
    return round(eq*coverage,6)
