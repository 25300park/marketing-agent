def assess_recoverability(*,exception_type,rollback_prepared,retry_safe):
    if retry_safe or rollback_prepared: r="RECOVERABLE"
    elif str(exception_type).upper() in ("AUTHORIZATION_DRIFT","TARGET_MISMATCH","PARAMETER_MISMATCH"): r="MANUAL_ONLY"
    else: r="UNKNOWN"
    return {"recoverability":r}
