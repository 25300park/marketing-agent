VARIANCE_VERSION = "EXECUTIVE_OUTCOME_VARIANCE/v1"

def classify_variance(*, target, actual):
    if target is None or actual is None:
        return {"variance_level":"UNKNOWN","variance_ratio":None}
    if target == 0:
        return {"variance_level":"NONE" if actual == 0 else "CRITICAL","variance_ratio":None}
    ratio = abs((actual-target)/target)
    level = "NONE" if ratio == 0 else "LOW" if ratio < .05 else "MEDIUM" if ratio < .15 else "HIGH" if ratio < .30 else "CRITICAL"
    return {"variance_level":level,"variance_ratio":round(ratio,6)}
