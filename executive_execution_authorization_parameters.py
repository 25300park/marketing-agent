from copy import deepcopy
def confirm_authorized_parameters(parameters,*,confirmed):
    data=deepcopy(parameters or {})
    return {"parameters":data,"parameters_confirmed":bool(confirmed),"execution_performed":False}
