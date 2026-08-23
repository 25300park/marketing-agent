EFFECTIVENESS_VERSION = "EXECUTIVE_DECISION_EFFECTIVENESS_EVALUATION/v1"

def evaluate_decision_effectiveness(*, positive_count, negative_count, unknown_count):
    p=int(positive_count or 0); n=int(negative_count or 0); u=int(unknown_count or 0)
    if p==0 and n==0 and u>0:
        return "UNKNOWN"
    if p>0 and n==0:
        return "EFFECTIVE"
    if n>0 and p==0:
        return "INEFFECTIVE"
    if p>0 and n>0:
        return "PARTIAL"
    return "UNKNOWN"
