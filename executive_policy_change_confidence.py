CONFIDENCE_VERSION = "EXECUTIVE_POLICY_CHANGE_CONFIDENCE/v1"

def calculate_change_confidence(*, learning_confidence, evidence_quality, validation_state, conflict_count):
    if validation_state == "BLOCKED":
        return 0.0
    lc=max(0.0,min(1.0,float(learning_confidence or 0)))
    eq={"HIGH":.95,"MEDIUM":.75,"LOW":.50,"UNKNOWN":0.0}.get(str(evidence_quality).upper(),0.0)
    score=(lc+eq)/2
    score *= max(0.0, 1.0 - min(int(conflict_count or 0),5)*.1)
    return round(score,6)
