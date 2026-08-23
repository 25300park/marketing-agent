def classify_human_corrective_decision(*,decision_state):
    s=str(decision_state or "UNKNOWN").upper()
    return s if s in ("APPROVED","REJECTED","DEFERRED","SUPERSEDED") else "UNKNOWN"
