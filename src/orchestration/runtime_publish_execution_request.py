from copy import deepcopy
def build_publish_execution_request(**kwargs):
    r=deepcopy(kwargs)
    r["execution_attempt"]=1
    r["immutable"]=True
    r["scope_expansion_allowed"]=False
    return r
