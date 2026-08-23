def validate_request_state(state):
    s=str(state or "UNKNOWN").upper()
    return {"request_state":s,"state_valid":s=="READY"}
