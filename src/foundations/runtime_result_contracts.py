from copy import deepcopy
def build_runtime_result(**kwargs):
    r=deepcopy(kwargs)
    r["execution_state"]=str(r.get("execution_state","UNKNOWN")).upper()
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["external_delivery_performed"]=False
    r["immutable"]=True
    return r
