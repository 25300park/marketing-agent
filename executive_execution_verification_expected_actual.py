from copy import deepcopy
def build_execution_expected_actual_view(*,expected,actual):
    e=deepcopy(expected or {}); a=deepcopy(actual or {})
    return {"expected":e,"actual":a,"comparison_state":"MATCH" if e==a else "MISMATCH","read_only":True}
