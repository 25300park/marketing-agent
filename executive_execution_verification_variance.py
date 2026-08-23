from copy import deepcopy
def detect_execution_variance(*,expected,actual):
    e=deepcopy(expected or {}); a=deepcopy(actual or {})
    return {"expected":e,"actual":a,"variance_detected":e!=a,"read_only":True}
