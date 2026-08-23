ACCOUNTABILITY_VERSION = "EXECUTIVE_DECISION_ACCOUNTABILITY/v1"

def build_decision_accountability(*, decision_id, owner_role, review_due, followup_required):
    return {
        "decision_id":str(decision_id),
        "owner_role":str(owner_role),
        "review_due":review_due,
        "followup_required":bool(followup_required),
        "accountability_state":"ACTIVE" if owner_role else "UNKNOWN",
    }
