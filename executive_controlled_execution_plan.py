from copy import deepcopy
def build_execution_plan(**kwargs):
    p=deepcopy(kwargs)
    p["execution_state"]="READY"; p["immutable"]=True
    return p
