def build_backoff_metadata(*,strategy,attempt_number,base_seconds):
    s=str(strategy or "NONE").upper()
    if s=="EXPONENTIAL":
        delay=base_seconds*(2**max(attempt_number-1,0))
    elif s=="FIXED":
        delay=base_seconds
    else:
        delay=0
    return {"backoff_strategy":s,"attempt_number":attempt_number,"retry_after_seconds":delay,"scheduler_created":False}
