def evaluate_attempt_guard(*,current_attempt,max_attempts):
    allowed=isinstance(current_attempt,int) and isinstance(max_attempts,int) and current_attempt<max_attempts
    return {"attempt_allowed":allowed,"next_attempt":current_attempt+1 if allowed else None,"attempt_limit_reached":not allowed}
