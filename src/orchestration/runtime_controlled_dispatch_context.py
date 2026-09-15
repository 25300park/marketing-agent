from copy import deepcopy
def build_execution_context(**kwargs):
    r=deepcopy(kwargs); r["immutable"]=True
    return r
