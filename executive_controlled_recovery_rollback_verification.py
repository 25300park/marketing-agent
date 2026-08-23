from copy import deepcopy
def verify_rollback_result(*,expected_restored_state,observed_state):
    e=deepcopy(expected_restored_state or {}); o=deepcopy(observed_state or {})
    return {"expected_restored_state":e,"observed_state":o,"verification_state":"ROLLBACK_VERIFIED" if e==o else "RECOVERY_RESULT_MISMATCH"}
