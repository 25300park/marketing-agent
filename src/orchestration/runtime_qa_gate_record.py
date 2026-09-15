from copy import deepcopy
def build_qa_gate_record(**kwargs):
    r=deepcopy(kwargs)
    r["blocking_findings"]=sorted(set(r.get("blocking_findings",[]) or []))
    r["warnings"]=sorted(set(r.get("warnings",[]) or []))
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["qa_state"]=str(r.get("qa_state","UNKNOWN")).upper()
    r["immutable"]=True
    r["override_allowed"]=False
    return r
