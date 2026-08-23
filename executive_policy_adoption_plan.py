from copy import deepcopy
ADOPTION_PLAN_VERSION = "EXECUTIVE_POLICY_ADOPTION_PLAN/v1"

def build_manual_adoption_plan(*, proposal_id, steps, owner_role):
    if not owner_role:
        raise ValueError("OWNER_ROLE_REQUIRED")
    return {
        "proposal_id":str(proposal_id),
        "steps":deepcopy(steps or []),
        "owner_role":str(owner_role),
        "execution_mode":"MANUAL_ONLY",
        "state":"PLANNED",
    }
