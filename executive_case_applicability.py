APPLICABILITY_VERSION = "EXECUTIVE_CASE_APPLICABILITY/v1"

def evaluate_case_applicability(*, requested_scope, case_scope, confidence):
    req=str(requested_scope or "").lower()
    case=str(case_scope or "").lower()
    if confidence is None:
        return "UNKNOWN"
    if req and req == case and float(confidence) >= .7:
        return "APPLICABLE"
    if req and req in case and float(confidence) >= .5:
        return "PARTIAL"
    if req and case and req != case:
        return "NOT_APPLICABLE"
    return "UNKNOWN"
