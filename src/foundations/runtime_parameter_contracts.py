from copy import deepcopy
FORBIDDEN_KEYS={"api_key","access_token","refresh_token","password","credential","credentials","secret","raw_shell","raw_python"}
def validate_runtime_parameters(parameters):
    p=deepcopy(parameters or {})
    valid=isinstance(p,dict) and not any(str(k).lower() in FORBIDDEN_KEYS for k in p)
    return {"parameters":p,"parameters_valid":valid}
