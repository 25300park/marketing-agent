from copy import deepcopy
def bind_publish_authorization_scope(**kwargs):
    r=deepcopy(kwargs); r["immutable"]=True; r["scope_expansion_allowed"]=False
    return r
