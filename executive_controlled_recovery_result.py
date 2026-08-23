from copy import deepcopy
def build_recovery_execution_result(**kwargs):
    r=deepcopy(kwargs)
    r["recovery_state"]=str(r.get("recovery_state","UNKNOWN")).upper()
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["immutable"]=True
    return r
