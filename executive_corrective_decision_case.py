from copy import deepcopy
CASE_VERSION = "EXECUTIVE_CORRECTIVE_DECISION_CASE/v1"

def build_corrective_decision_case(*, corrective_decision_id, review_id, decision_id, owner_role, evidence_refs):
    if not corrective_decision_id or not review_id or not decision_id or not owner_role:
        raise ValueError("CORRECTIVE_DECISION_CASE_REQUIRED")
    return {
        "corrective_decision_id":str(corrective_decision_id),
        "review_id":str(review_id),
        "decision_id":str(decision_id),
        "owner_role":str(owner_role),
        "case_state":"OPEN",
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "approval_authority":"HUMAN_ONLY",
        "execution_authority":"NONE",
    }
