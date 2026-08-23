from copy import deepcopy
def assess_residual_variance(*,expected,observed):
    e=deepcopy(expected or {}); o=deepcopy(observed or {})
    return {"expected":e,"observed":o,"residual_variance":e!=o,"read_only":True}
