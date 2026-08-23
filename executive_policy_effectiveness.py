EFFECTIVENESS_VERSION = "EXECUTIVE_POLICY_EFFECTIVENESS/v1"

def evaluate_policy_effectiveness(*, validation_state, followup_state, rollback_triggered):
    validation = str(validation_state or "UNKNOWN").upper()
    followup = str(followup_state or "UNKNOWN").upper()

    if rollback_triggered is True:
        return "INEFFECTIVE"
    if validation == "FAIL":
        return "INEFFECTIVE"
    if validation == "PASS" and followup == "NONE":
        return "EFFECTIVE"
    if validation in ("READY","PENDING") or followup == "REVIEW_REQUIRED":
        return "PARTIAL"
    return "UNKNOWN"
