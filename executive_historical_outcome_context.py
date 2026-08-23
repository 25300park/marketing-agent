from copy import deepcopy
OUTCOME_CONTEXT_VERSION = "EXECUTIVE_HISTORICAL_OUTCOME_CONTEXT/v1"

def build_historical_outcome_context(*, knowledge_id, policy_id, effectiveness, closure_state, evidence_refs):
    return {
        "knowledge_id":str(knowledge_id),
        "policy_id":str(policy_id),
        "effectiveness":str(effectiveness or "UNKNOWN").upper(),
        "closure_state":str(closure_state or "UNKNOWN").upper(),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
    }
