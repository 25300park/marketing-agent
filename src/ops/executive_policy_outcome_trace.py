import hashlib,json
from copy import deepcopy
TRACE_VERSION = "EXECUTIVE_POLICY_OUTCOME_TRACE/v1"

def build_policy_outcome_trace(*, proposal_id, adoption_id, validation_refs, evidence_refs):
    payload={
        "proposal_id":str(proposal_id),
        "adoption_id":str(adoption_id),
        "validation_refs":sorted(set(deepcopy(validation_refs or []))),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
    }
    canonical=json.dumps(payload,sort_keys=True,separators=(",",":"))
    return {**payload,"trace_fingerprint":hashlib.sha256(canonical.encode()).hexdigest()}
