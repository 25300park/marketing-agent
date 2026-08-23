POST_VALIDATION_VERSION = "EXECUTIVE_POST_ADOPTION_VALIDATION/v1"

def evaluate_post_adoption_validation(*, checks_passed, checks_total, critical_failure=False):
    if critical_failure:
        return {"validation_state":"FAIL","completion_ratio":0.0}
    total=int(checks_total or 0); passed=int(checks_passed or 0)
    if total<=0:
        return {"validation_state":"UNKNOWN","completion_ratio":0.0}
    ratio=passed/total
    state="PASS" if passed==total else "READY" if passed>0 else "PENDING"
    return {"validation_state":state,"completion_ratio":round(ratio,6)}
