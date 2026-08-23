from copy import deepcopy
def verify_retry_result(*,expected,observed):
    e=deepcopy(expected or {}); o=deepcopy(observed or {})
    return {"expected":e,"observed":o,"verification_state":"RECOVERY_VERIFIED" if e==o else "RECOVERY_RESULT_MISMATCH"}
