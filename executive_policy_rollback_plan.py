from copy import deepcopy
ROLLBACK_VERSION = "EXECUTIVE_POLICY_ROLLBACK_PLAN/v1"

def build_rollback_plan(*, proposal_id, rollback_steps, trigger_conditions):
    steps=deepcopy(rollback_steps or [])
    triggers=deepcopy(trigger_conditions or [])
    state="DEFINED" if steps and triggers else "INCOMPLETE"
    return {"proposal_id":str(proposal_id),"rollback_steps":steps,"trigger_conditions":triggers,"rollback_state":state}
