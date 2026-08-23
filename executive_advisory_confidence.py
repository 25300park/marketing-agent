CONFIDENCE_VERSION = "EXECUTIVE_ADVISORY_CONFIDENCE/v1"

def calculate_advisory_confidence(*, consensus_strength, evidence_quality, conflict_state):
    if conflict_state=="CONFLICTED":
        return 0.0
    cs=max(0.0,min(1.0,float(consensus_strength or 0)))
    eq={"HIGH":.95,"MEDIUM":.75,"LOW":.50,"UNKNOWN":0.0}.get(str(evidence_quality).upper(),0.0)
    return round((cs+eq)/2,6)
