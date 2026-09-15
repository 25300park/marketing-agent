FORBIDDEN={"raw_python","raw_shell","api_key","secret","password","access_token"}
def map_command_parameters(parameters):
    p=dict(parameters or {})
    valid=isinstance(p,dict) and not any(str(k).lower() in FORBIDDEN for k in p)
    return {"parameters":p,"mapping_state":"VALID" if valid else "BLOCKED"}
