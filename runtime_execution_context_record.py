from copy import deepcopy
def build_execution_context_record(**kwargs):
    r=deepcopy(kwargs)
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["execution_mode"]=str(r.get("execution_mode","UNKNOWN")).upper()
    r["immutable"]=True
    r["external_delivery_allowed"]=False
    r["retargeting_allowed"]=False
    r["mutation_allowed"]=False
    return r
