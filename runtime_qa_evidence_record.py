from copy import deepcopy
def build_qa_evidence_record(**kwargs):
    r=deepcopy(kwargs)
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["immutable"]=True
    return r
