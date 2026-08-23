REVIEW_RECORD_VERSION = "EXECUTIVE_POLICY_REVIEW_RECORD/v1"

def build_policy_review_record(*, proposal_id, reviewer_role, decision_state, review_note):
    allowed=("APPROVED_FOR_MANUAL_ADOPTION","DEFERRED","REJECTED","BLOCKED","UNKNOWN")
    state=str(decision_state or "UNKNOWN").upper()
    if state not in allowed:
        raise ValueError("INVALID_POLICY_REVIEW_DECISION")
    return {"proposal_id":str(proposal_id),"reviewer_role":str(reviewer_role),"decision_state":state,"review_note":str(review_note),"authority":"HUMAN_ONLY"}
