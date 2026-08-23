RESULT_COMPARISON_VERSION = "EXECUTIVE_ADOPTION_RESULT_COMPARISON/v1"

def compare_adoption_result(*, expected, actual):
    if expected is None or actual is None:
        return {"outcome_state":"UNKNOWN","delta":None}
    delta=actual-expected
    state="VERIFIED" if delta==0 else "PARTIAL"
    return {"outcome_state":state,"delta":delta}
