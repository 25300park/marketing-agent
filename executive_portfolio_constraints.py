CONSTRAINT_VERSION = "EXECUTIVE_PORTFOLIO_CONSTRAINTS/v1"

def evaluate_constraints(*, required_capacity, available_capacity):
    if required_capacity is None or available_capacity is None:
        return {"status":"UNKNOWN","gap":None}
    gap=available_capacity-required_capacity
    return {"status":"SATISFIED" if gap>=0 else "CONSTRAINED","gap":gap}
