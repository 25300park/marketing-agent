VARIANCE_VERSION = "EXECUTIVE_OUTCOME_VARIANCE_CLASSIFICATION/v1"

def classify_outcome_variance(*, variance_ratio):
    if variance_ratio is None:
        return "UNKNOWN"
    value=float(variance_ratio)
    if value <= -.20:
        return "MATERIAL_NEGATIVE"
    if value < -.05:
        return "MODERATE_NEGATIVE"
    if value < .05:
        return "WITHIN_TOLERANCE"
    if value < .20:
        return "MODERATE_POSITIVE"
    return "MATERIAL_POSITIVE"
