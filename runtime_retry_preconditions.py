from copy import deepcopy
def recheck_retry_preconditions(items):
    rows=[deepcopy(x) for x in (items or [])]
    valid=all(bool(x.get("valid")) for x in rows)
    return {"preconditions":rows,"preconditions_valid":valid}
