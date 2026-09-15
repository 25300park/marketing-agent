from copy import deepcopy
def snapshot_execution_parameters(parameters):
    p=deepcopy(parameters or {})
    return {"parameters_snapshot":p,"immutable_snapshot":True}
