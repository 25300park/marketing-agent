import hashlib,json
from copy import deepcopy
TRACE_VERSION = "EXECUTIVE_DECISION_GOVERNANCE_TRACE/v1"

def build_governance_trace(*, decision_id, validation_id, advisory_id, knowledge_refs, evidence_refs):
    payload={
        "decision_id":str(decision_id),
        "validation_id":str(validation_id),
        "advisory_id":str(advisory_id),
        "knowledge_refs":sorted(set(deepcopy(knowledge_refs or []))),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
    }
    canonical=json.dumps(payload,sort_keys=True,separators=(",",":"))
    return {**payload,"trace_fingerprint":hashlib.sha256(canonical.encode()).hexdigest()}
