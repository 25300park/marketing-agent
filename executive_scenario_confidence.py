CONFIDENCE_VERSION = "EXECUTIVE_SCENARIO_CONFIDENCE/v1"

def calculate_scenario_confidence(*, evidence_quality, freshness, lineage_status, assumption_confidence):
    if lineage_status != "VALID" or freshness == "UNKNOWN":
        return 0.0
    evidence = {"HIGH":0.95,"MEDIUM":0.75,"LOW":0.50,"UNKNOWN":0.0}.get(str(evidence_quality).upper(),0.0)
    assumption = 0.0 if assumption_confidence is None else max(0.0,min(1.0,float(assumption_confidence)))
    result = (evidence + assumption) / 2
    if freshness == "STALE": result *= 0.80
    elif freshness == "EXPIRED": result *= 0.40
    return round(result,6)
