def recheck_retry_context_integrity(*,expected_context_fingerprint,observed_context_fingerprint,expected_result_fingerprint,observed_result_fingerprint):
    valid=bool(expected_context_fingerprint) and bool(expected_result_fingerprint) and expected_context_fingerprint==observed_context_fingerprint and expected_result_fingerprint==observed_result_fingerprint
    return {"context_integrity_valid":valid}
