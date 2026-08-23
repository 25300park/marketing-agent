EFFECTIVENESS_VERSION = "EXECUTIVE_DECISION_EFFECTIVENESS/v1"

def evaluate_decision_effectiveness(*, outcome_state, variance_level):
    outcome = str(outcome_state or "UNKNOWN").upper()
    variance = str(variance_level or "UNKNOWN").upper()
    if outcome == "UNKNOWN" or variance == "UNKNOWN":
        return "UNKNOWN"
    if outcome == "ON_TRACK" and variance in ("NONE","LOW"):
        return "EFFECTIVE"
    if outcome in ("ON_TRACK","WATCH") and variance in ("LOW","MEDIUM"):
        return "PARTIAL"
    if outcome in ("OFF_TRACK","FAILED") or variance in ("HIGH","CRITICAL"):
        return "INEFFECTIVE"
    return "PARTIAL"
