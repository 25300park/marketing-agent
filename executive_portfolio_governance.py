GOVERNANCE_VERSION = "EXECUTIVE_PORTFOLIO_GOVERNANCE/v1"
FORBIDDEN_AUTOMATED_ACTIONS=("EXECUTE","APPROVE","PUBLISH","ACTIVATE","CHANGE_BUDGET","CHANGE_PROVIDER","CEO_OVERRIDE")

def evaluate_governance(*, requested_action, human_review_required=True):
    action=str(requested_action or "").upper()
    if any(token in action for token in FORBIDDEN_AUTOMATED_ACTIONS):
        return {"governance_status":"BLOCKED","reason":"AUTOMATED_ACTION_FORBIDDEN"}
    if human_review_required is not True:
        return {"governance_status":"BLOCKED","reason":"HUMAN_REVIEW_REQUIRED"}
    return {"governance_status":"VALID","reason":"ADVISORY_ONLY"}
