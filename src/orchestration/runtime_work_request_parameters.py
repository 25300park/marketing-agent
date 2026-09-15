from copy import deepcopy
def snapshot_parameters(parameters):
    p=deepcopy(parameters or {})
    return {"parameters_snapshot":p,"parameters_valid":isinstance(p,dict),"immutable_snapshot":True}
