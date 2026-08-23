THRESHOLD_VERSION = "EXECUTIVE_DECISION_THRESHOLDS/v1"
def detect_exception(*, value, warning_below=None, critical_below=None, warning_above=None, critical_above=None):
    if value is None: return "UNKNOWN"
    if critical_below is not None and value<critical_below: return "CRITICAL"
    if critical_above is not None and value>critical_above: return "CRITICAL"
    if warning_below is not None and value<warning_below: return "WARNING"
    if warning_above is not None and value>warning_above: return "WARNING"
    return "NORMAL"
