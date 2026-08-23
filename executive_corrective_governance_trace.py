import hashlib,json
from copy import deepcopy
def build_corrective_governance_trace(*,record_id,corrective_decision_id,review_id,source_decision_id,evidence_refs):
    p={"record_id":str(record_id),"corrective_decision_id":str(corrective_decision_id),"review_id":str(review_id),"source_decision_id":str(source_decision_id),"evidence_refs":sorted(set(deepcopy(evidence_refs or [])))}
    c=json.dumps(p,sort_keys=True,separators=(",",":"))
    return {**p,"trace_fingerprint":hashlib.sha256(c.encode()).hexdigest()}
