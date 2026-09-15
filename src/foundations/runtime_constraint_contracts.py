from copy import deepcopy
def validate_runtime_constraints(constraints):
    c=deepcopy(constraints or {})
    valid=isinstance(c,dict) and c.get("mock_only") is True and c.get("no_external_delivery") is True
    return {"constraints":c,"constraints_valid":valid}
