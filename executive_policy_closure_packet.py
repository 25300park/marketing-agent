from copy import deepcopy
PACKET_VERSION = "EXECUTIVE_POLICY_CLOSURE_PACKET/v1"

def build_policy_closure_packet(*, adoption_record, effectiveness, closure_state, rollback_outcome, followup_state, evidence_refs):
    return {
        "adoption_record":deepcopy(adoption_record),
        "effectiveness":str(effectiveness),
        "closure_state":str(closure_state),
        "rollback_outcome":deepcopy(rollback_outcome),
        "followup_state":str(followup_state),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "closure_authority":"HUMAN_ONLY",
    }
