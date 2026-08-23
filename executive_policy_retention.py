RETENTION_VERSION = "EXECUTIVE_POLICY_RETENTION/v1"

def evaluate_retention(*, legal_hold, audit_required, age_days, minimum_retention_days):
    if legal_hold:
        return "RETAIN"
    if audit_required:
        return "RETAIN"
    if age_days is None or minimum_retention_days is None:
        return "UNKNOWN"
    if int(age_days) >= int(minimum_retention_days):
        return "PURGE_ELIGIBLE"
    return "RETAIN"
