from copy import deepcopy
def build_retry_preparation_record(**kwargs):
    r=deepcopy(kwargs)
    r["blocking_reasons"]=sorted(set(r.get("blocking_reasons",[]) or []))
    r["immutable"]=True
    r["retry_executed"]=False
    r["redispatch_performed"]=False
    return r
