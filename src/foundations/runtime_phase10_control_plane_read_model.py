from copy import deepcopy
def build_phase10_control_plane_read_model(**kwargs):
    r=deepcopy(kwargs)
    r["read_only"]=True
    r["immutable"]=True
    r["mutation_allowed"]=False
    return r
