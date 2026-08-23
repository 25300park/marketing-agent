COMPARISON_VERSION = "EXECUTIVE_EXPECTED_ACTUAL_COMPARISON/v1"

def compare_expected_actual(*, expected, actual, tolerance=0.0):
    if expected is None or actual is None:
        return {"comparison_state":"UNKNOWN","variance":None}
    variance=float(actual)-float(expected)
    tol=abs(float(tolerance or 0))
    if variance > tol:
        state="ABOVE_EXPECTATION"
    elif variance < -tol:
        state="BELOW_EXPECTATION"
    else:
        state="WITHIN_EXPECTATION"
    return {"comparison_state":state,"variance":variance}
