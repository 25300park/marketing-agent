import hashlib,json
from copy import deepcopy
TRACE_VERSION = "EXECUTIVE_POLICY_ARCHIVE_TRACE/v1"

def build_archive_trace(*, policy_id, version, closure_ref, knowledge_refs, evidence_refs):
    payload={
        "policy_id":str(policy_id),
        "version":str(version),
        "closure_ref":str(closure_ref),
        "knowledge_refs":sorted(set(deepcopy(knowledge_refs or []))),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
    }
    canonical=json.dumps(payload,sort_keys=True,separators=(",",":"))
    return {**payload,"trace_fingerprint":hashlib.sha256(canonical.encode()).hexdigest()}
