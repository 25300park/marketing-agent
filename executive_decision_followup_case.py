from copy import deepcopy
FOLLOWUP_CASE_VERSION = "EXECUTIVE_DECISION_FOLLOWUP_CASE/v1"

def build_followup_case(*, case_id, decision_id, owner_role, review_due, evidence_refs):
    if not case_id or not decision_id or not owner_role:
        raise ValueError("FOLLOWUP_CASE_REQUIRED")
    return {
        "case_id":str(case_id),
        "decision_id":str(decision_id),
        "owner_role":str(owner_role),
        "review_due":review_due,
        "case_state":"OPEN",
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "execution_authority":"NONE",
    }
