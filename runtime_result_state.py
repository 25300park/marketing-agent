def classify_result_state(*,execution_state,output_valid,output_complete):
    s=str(execution_state or "UNKNOWN").upper()
    if s=="SUCCEEDED":
        state="SUCCEEDED" if output_valid and output_complete else "PARTIAL" if output_valid else "FAILED"
    elif s in ("FAILED","REJECTED","TIMED_OUT","CANCELLED"):
        state=s
    elif s=="RUNNING":
        state="RUNNING"
    else:
        state="UNKNOWN"
    return {"result_state":state}
