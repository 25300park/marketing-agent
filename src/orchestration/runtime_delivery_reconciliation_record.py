from copy import deepcopy
def build_delivery_reconciliation_record(**kwargs):
    r=deepcopy(kwargs)
    r["reconciliation_findings"]=sorted(set(r.get("reconciliation_findings",[]) or []))
    r["immutable"]=True
    r["mutation_allowed"]=False
    return r
