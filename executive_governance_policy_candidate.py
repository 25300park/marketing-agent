from copy import deepcopy
POLICY_CANDIDATE_VERSION = "EXECUTIVE_GOVERNANCE_POLICY_CANDIDATE/v1"
FORBIDDEN = ("EXECUTE","APPROVE","PUBLISH","ACTIVATE","CHANGE_BUDGET","CHANGE_PROVIDER","OVERRIDE")

def build_policy_candidate(*, candidate_id, title, rationale, proposed_scope, evidence_refs):
    scope=str(proposed_scope or "").upper()
    if any(x in scope for x in FORBIDDEN):
        raise ValueError("POLICY_CANDIDATE_EXECUTION_AUTHORITY_FORBIDDEN")
    return {
        "candidate_id":str(candidate_id),
        "title":str(title),
        "rationale":str(rationale),
        "proposed_scope":scope,
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "state":"DRAFT",
        "decision_authority":"HUMAN_ONLY",
    }
