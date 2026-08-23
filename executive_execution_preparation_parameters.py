from copy import deepcopy
def prepare_execution_parameters(parameters):
    data=deepcopy(parameters or {})
    invalid=any(k in {"execute","authorized","authorization_token"} for k in data)
    return {"parameters":data,"validated":not invalid,"execution_authority":"NONE"}
