from copy import deepcopy
def assess_recovery_objective(*,expected_outcome,observed_outcome):
    e=deepcopy(expected_outcome or {}); o=deepcopy(observed_outcome or {})
    return {"expected_outcome":e,"observed_outcome":o,"objective_state":"ACHIEVED" if e==o else "NOT_ACHIEVED"}
