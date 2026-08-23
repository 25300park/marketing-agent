from copy import deepcopy
def build_recovery_execution_plan(**kwargs):
    r=deepcopy(kwargs); r["recovery_state"]="READY"; r["immutable"]=True; return r
