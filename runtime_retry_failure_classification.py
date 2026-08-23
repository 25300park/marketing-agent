def classify_failure_state(result_state):
    s=str(result_state or "UNKNOWN").upper()
    mapping={"SUCCEEDED":"NONE","PARTIAL":"VALIDATION","FAILED":"AGENT","REJECTED":"MANUAL","TIMED_OUT":"TIMEOUT","CANCELLED":"MANUAL","UNKNOWN":"UNKNOWN"}
    return {"result_state":s,"failure_class":mapping.get(s,"UNKNOWN")}
