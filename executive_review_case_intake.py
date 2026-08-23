from copy import deepcopy
REVIEW_CASE_VERSION = "EXECUTIVE_REVIEW_CASE_INTAKE/v1"

def build_review_case(*, review_id, case_id, decision_id, owner_role, evidence_refs):
    if not review_id or not case_id or not decision_id or not owner_role:
        raise ValueError("REVIEW_CASE_REQUIRED")
    return {
        "review_id":str(review_id),
        "case_id":str(case_id),
        "decision_id":str(decision_id),
        "owner_role":str(owner_role),
        "review_state":"OPEN",
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "execution_authority":"NONE",
    }
