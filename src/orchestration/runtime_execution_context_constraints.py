from copy import deepcopy
def snapshot_execution_constraints(constraints):
    c=deepcopy(constraints or {})
    valid=isinstance(c,dict) and c.get("mock_only") is True and c.get("no_external_delivery") is True
    return {"constraints_snapshot":c,"constraints_valid":valid,"immutable_snapshot":True}
