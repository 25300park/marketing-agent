CONFIDENCE_VERSION = "EXECUTIVE_DECISION_PREPARATION_CONFIDENCE/v1"

def calculate_preparation_confidence(*, evidence_quality, assumption_state, conflict_state, option_state):
    if conflict_state=="BLOCKED" or assumption_state=="BLOCKED" or option_state=="BLOCKED":
        return 0.0
    eq={"HIGH":.95,"MEDIUM":.75,"LOW":.50,"UNKNOWN":0.0}.get(str(evidence_quality).upper(),0.0)
    multiplier=1.0
    if assumption_state=="PARTIAL": multiplier*=.8
    if option_state=="DEGRADED": multiplier*=.8
    return round(eq*multiplier,6)
