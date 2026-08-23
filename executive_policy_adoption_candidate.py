from copy import deepcopy
CANDIDATE_VERSION = "EXECUTIVE_POLICY_ADOPTION_CANDIDATE/v1"

def build_adoption_candidate(*, proposal_id, review_state, adoption_plan, rollback_plan, evidence_refs):
    if str(review_state).upper() != "APPROVED_FOR_MANUAL_ADOPTION":
        raise ValueError("MANUAL_ADOPTION_APPROVAL_REQUIRED")
    return {
        "proposal_id": str(proposal_id),
        "review_state": "APPROVED_FOR_MANUAL_ADOPTION",
        "adoption_plan": deepcopy(adoption_plan or {}),
        "rollback_plan": deepcopy(rollback_plan or {}),
        "evidence_refs": sorted(set(deepcopy(evidence_refs or []))),
        "execution_mode": "MANUAL_ONLY",
        "state": "DRAFT",
    }
