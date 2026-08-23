from copy import deepcopy
PROPOSAL_VERSION = "EXECUTIVE_POLICY_CHANGE_PROPOSAL/v1"
FORBIDDEN_SCOPE_TOKENS = ("EXECUTE","PUBLISH","ACTIVATE","CHANGE_BUDGET","CHANGE_PROVIDER","AUTO_APPLY","AUTO_APPROVE")

def build_policy_change_proposal(*, proposal_id, title, rationale, proposed_scope, evidence_refs):
    scope = str(proposed_scope or "").upper()
    if any(token in scope for token in FORBIDDEN_SCOPE_TOKENS):
        raise ValueError("POLICY_CHANGE_AUTONOMOUS_AUTHORITY_FORBIDDEN")
    return {
        "proposal_id": str(proposal_id),
        "title": str(title),
        "rationale": str(rationale),
        "proposed_scope": scope,
        "evidence_refs": sorted(set(deepcopy(evidence_refs or []))),
        "state": "DRAFT",
        "adoption_authority": "HUMAN_ONLY",
    }
