ROLLBACK_OUTCOME_VERSION = "EXECUTIVE_POLICY_ROLLBACK_OUTCOME/v1"

def evaluate_rollback_outcome(*, rollback_triggered, rollback_completed, rollback_evidence_count):
    if not rollback_triggered:
        return {"rollback_state":"NOT_REQUIRED"}
    if rollback_completed is True and int(rollback_evidence_count or 0) > 0:
        return {"rollback_state":"ROLLED_BACK"}
    if rollback_completed is False:
        return {"rollback_state":"BLOCKED"}
    return {"rollback_state":"UNKNOWN"}
