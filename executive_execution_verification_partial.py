def classify_execution_reconciliation(*,recorded_state,variance_detected):
    s=str(recorded_state or "UNKNOWN").upper()
    needed=bool(variance_detected) or s in ("PARTIAL","FAILED","ROLLBACK_REQUIRED")
    return {"reconciliation_state":"RECONCILIATION_REQUIRED" if needed else "NOT_REQUIRED"}
