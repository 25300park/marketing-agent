ROLLBACK_READINESS_VERSION = "EXECUTIVE_ADOPTION_ROLLBACK_READINESS/v1"

def evaluate_rollback_readiness(*, rollback_state, owner_assigned, trigger_count):
    if rollback_state != "DEFINED":
        return "BLOCKED"
    if owner_assigned is not True:
        return "INCOMPLETE"
    if int(trigger_count or 0) <= 0:
        return "INCOMPLETE"
    return "READY"
