from copy import deepcopy
VALIDATION_PLAN_VERSION = "EXECUTIVE_ADOPTION_VALIDATION_PLAN/v1"

def build_post_adoption_validation_plan(*, proposal_id, checks, success_criteria, observation_window):
    return {
        "proposal_id":str(proposal_id),
        "checks":deepcopy(checks or []),
        "success_criteria":deepcopy(success_criteria or {}),
        "observation_window":str(observation_window),
        "state":"PENDING",
    }
