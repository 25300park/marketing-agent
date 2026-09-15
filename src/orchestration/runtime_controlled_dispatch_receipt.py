from copy import deepcopy
def build_dispatch_receipt(**kwargs):
    r=deepcopy(kwargs)
    r["dispatch_state"]=str(r.get("dispatch_state","UNKNOWN")).upper()
    r["immutable"]=True
    return r
