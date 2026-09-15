from copy import deepcopy
def build_terminal_failure_record(**kwargs):
    r=deepcopy(kwargs)
    r["immutable"]=True
    return r
