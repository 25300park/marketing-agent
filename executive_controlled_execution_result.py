from copy import deepcopy
def build_execution_result(**kwargs):
    r=deepcopy(kwargs)
    r["execution_state"]=str(r.get("execution_state","UNKNOWN")).upper()
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["immutable"]=True
    return r
