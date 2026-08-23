from copy import deepcopy
CLOSURE_RECORD_VERSION = "EXECUTIVE_POLICY_CLOSURE_RECORD/v1"

def build_policy_closure_record(*, closure_id, proposal_id, closure_state, effectiveness, evidence_refs):
    if not closure_id or not proposal_id:
        raise ValueError("POLICY_CLOSURE_RECORD_REQUIRED")
    return {
        "closure_id":str(closure_id),
        "proposal_id":str(proposal_id),
        "closure_state":str(closure_state or "UNKNOWN").upper(),
        "effectiveness":str(effectiveness or "UNKNOWN").upper(),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "authority":"HUMAN_CONFIRMED",
    }
