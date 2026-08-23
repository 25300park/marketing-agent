from copy import deepcopy
def assess_resolution(*,expected,observed):
    e=deepcopy(expected or {}); o=deepcopy(observed or {})
    return {"expected":e,"observed":o,"resolution_state":"RESOLVED" if e==o else "UNRESOLVED","read_only":True}
